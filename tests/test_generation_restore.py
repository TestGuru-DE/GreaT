"""Rueckgaengig fuer das Loeschen einer Generierung: Schnappschuss beim Loeschen,
Wiederherstellen mit Testfaellen, Werten und Ergebnissen; Schutz gegen veraenderte Daten."""
import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def project_gen(auth_client):
    db = SessionLocal()
    p = models.Project(name="Rueckgaengig Generierung")
    db.add(p)
    db.flush()
    for i, (name, vals) in enumerate({"Gewicht": ["leicht", "schwer"], "Zone": ["EU", "Welt"]}.items()):
        c = models.Category(project_id=p.id, name=name, order_index=i)
        db.add(c)
        db.flush()
        for j, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j))
    db.commit()
    pid = p.id
    db.close()
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"})
    assert r.status_code == 200, r.text
    gid = r.json()["generation_id"]
    assert auth_client.patch(f"/api/generations/{gid}/rename", json={"name": "Erste Runde"}).status_code == 200
    return pid, gid


def _cases(client, gid):
    return [(tc["name"], sorted(tc["assignments"].items()))
            for tc in client.get(f"/api/generations/{gid}/testcases").json()["testcases"]]


def test_delete_without_undo_returns_no_snapshot(auth_client, project_gen):
    _, gid = project_gen
    body = auth_client.delete(f"/api/generations/{gid}").json()
    assert body == {"ok": True, "id": gid}


def test_restore_brings_back_testcases_and_name(auth_client, project_gen):
    pid, gid = project_gen
    before = _cases(auth_client, gid)
    r = auth_client.delete(f"/api/generations/{gid}?undo=true")
    assert r.status_code == 200
    snap = r.json()["restore"]
    assert auth_client.get(f"/api/generations/{gid}/testcases").status_code == 404
    r = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap)
    assert r.status_code == 201, r.text
    new_id = r.json()["id"]
    assert r.json()["name"] == "Erste Runde"
    assert _cases(auth_client, new_id) == before
    names = [g["name"] for g in auth_client.get(f"/api/projects/{pid}/generations").json()]
    assert "Erste Runde" in names


def test_restore_keeps_result_source_and_relinks_derived_generations(auth_client, project_gen):
    pid, gid = project_gen
    db = SessionLocal()
    try:
        tv = (db.query(models.TestCaseValue).join(models.TestCase)
              .filter(models.TestCase.generation_id == gid).first())
        tv.source = "manual"
        child = models.Generation(project_id=pid, strategy="all", base_generation_id=gid)
        db.add(child)
        db.commit()
        child_id, tv_value = child.id, tv.value
    finally:
        db.close()
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    new_id = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap).json()["id"]
    db = SessionLocal()
    try:
        assert db.get(models.Generation, child_id).base_generation_id == new_id
        sources = [v.source for v in db.query(models.TestCaseValue).join(models.TestCase)
                   .filter(models.TestCase.generation_id == new_id, models.TestCaseValue.value == tv_value)]
        assert "manual" in sources
    finally:
        db.close()


def test_restore_rejects_tampered_snapshot(auth_client, project_gen):
    pid, gid = project_gen
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    snap["data"]["generation"]["name"] = "Untergeschoben"
    r = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap)
    assert r.status_code == 400
    assert auth_client.get(f"/api/projects/{pid}/generations").json() == []


def test_restore_rejects_snapshot_of_other_project(auth_client, project_gen):
    pid, gid = project_gen
    other = auth_client.post("/api/projects", json={"name": "Anderes Projekt fuer Restore"}).json()["id"]
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    assert auth_client.post(f"/api/projects/{other}/generations/restore", json=snap).status_code == 400


def test_restore_rejects_expired_snapshot(auth_client, project_gen, monkeypatch):
    from app import generation_restore
    pid, gid = project_gen
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    monkeypatch.setattr(generation_restore.time, "time", lambda: snap["data"]["issued_at"] + 13 * 3600)
    assert auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap).status_code == 400


def test_restore_drops_references_to_deleted_categories(auth_client, project_gen):
    pid, gid = project_gen
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    zone = next(c for c in auth_client.get(f"/api/projects/{pid}/categories").json() if c["name"] == "Zone")
    assert auth_client.delete(f"/api/categories/{zone['id']}").status_code in (200, 204)
    new_id = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap).json()["id"]
    db = SessionLocal()
    try:
        vals = (db.query(models.TestCaseValue).join(models.TestCase)
                .filter(models.TestCase.generation_id == new_id, models.TestCaseValue.category_name == "Zone").all())
        assert vals and all(v.category_id is None for v in vals)
    finally:
        db.close()


def test_restore_keeps_default_display_name(auth_client, project_gen):
    """Eine Generierung ohne eigenen Namen behaelt ihren angezeigten Namen, obwohl die Nummer neu ist."""
    pid, _ = project_gen
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "each"})
    second = r.json()["generation_id"]
    shown = next(g["name"] for g in auth_client.get(f"/api/projects/{pid}/generations").json() if g["id"] == second)
    assert shown.startswith(f"#{second} ")
    first = next(g["id"] for g in auth_client.get(f"/api/projects/{pid}/generations").json() if g["id"] != second)
    snap = auth_client.delete(f"/api/generations/{first}?undo=true").json()["restore"]
    snap2 = auth_client.delete(f"/api/generations/{second}?undo=true").json()["restore"]
    auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap)
    new_id = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap2).json()["id"]
    names = {g["id"]: g["name"] for g in auth_client.get(f"/api/projects/{pid}/generations").json()}
    assert names[new_id] == shown
