"""Alle Beispielprojekte nach "Datenbank zuruecksetzen", auch in der gepackten Windows-EXE.

Regression: GREAT.spec lieferte den Ordner examples/ nicht mit, und der Pfad zeigte in der EXE
ausserhalb des Entpackordners; dort fehlten die Beispiele.
"""
import pathlib
import sys

from app import seed_example

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_spec_packs_examples():
    spec = (ROOT / "GREAT.spec").read_text(encoding="utf-8")
    assert 'datas.append((str(examples_dir), "examples"))' in spec


def test_examples_dir_in_frozen_exe(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert seed_example._examples_dir() == tmp_path / "examples"


def test_examples_dir_from_source():
    assert seed_example._examples_dir() == ROOT / "examples"
    assert len(seed_example.example_files()) >= 5


def test_reset_restores_all_examples(admin_client):
    names = []
    for path in seed_example.example_files():
        from app.model_io import from_yaml
        names.append(from_yaml(path.read_text(encoding="utf-8")).project_name)
    admin_client.post("/api/projects", json={"name": "Wird geloescht"})
    r = admin_client.post("/api/backup/reset", json={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    projects = sorted(p["name"] for p in admin_client.get("/api/projects").json())
    assert projects == sorted(names)


def test_porto_example_has_project_info_and_backfills_existing():
    """Das Porto-Beispiel bringt Projektinformationen mit; bestehende Installationen erhalten sie einmalig."""
    from app import models
    from app.database import SessionLocal
    from app.project_info import load_info
    db = SessionLocal()
    try:
        porto = db.query(models.Project).filter_by(name="Portoberechnung (Beispiel)").first()
        if porto is None:
            seed_example.seed_example_project(db, force=True)
            porto = db.query(models.Project).filter_by(name="Portoberechnung (Beispiel)").one()
        porto.info_json = None  # Stand einer aelteren Installation
        db.commit()
        seed_example.seed_example_project(db, force=True)
        db.refresh(porto)
        info = load_info(porto.info_json)
        assert info.test_object == "Portorechner im Webshop"
        assert [r.id for r in info.requirements] == ["PORTO-1", "PORTO-2", "DOKU-1"]
        assert all(r.link.startswith("https://") and "jira" not in r.link for r in info.requirements)
        # Vorhandene eigene Angaben bleiben unveraendert
        porto.info_json = '{"test_object": "Eigene Angabe"}'
        db.commit()
        seed_example.seed_example_project(db, force=True)
        db.refresh(porto)
        assert load_info(porto.info_json).test_object == "Eigene Angabe"
    finally:
        db.close()
