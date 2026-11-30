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
    r = admin_client.post("/api/backup/reset")
    assert r.status_code == 200, r.text
    projects = sorted(p["name"] for p in admin_client.get("/api/projects").json())
    assert projects == sorted(names)
