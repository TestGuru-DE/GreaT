"""Projektgruppen: anlegen, Projekte zuordnen, Sichtbarkeit und Rechte, aufloesen, Archivdatei."""
import io
import zipfile

import pytest

from app import models
from app.database import SessionLocal
from tests.test_project_archive import _make_token_client


@pytest.fixture(autouse=True)
def _clean():
    def wipe():
        db = SessionLocal()
        try:
            for p in db.query(models.Project).filter(models.Project.name.like("PG %")).all():
                db.delete(p)
            db.query(models.ProjectGroup).delete()
            db.commit()
        finally:
            db.close()
    wipe()
    yield
    wipe()


def _project(client, name):
    r = client.post("/api/projects", json={"name": name})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_group_lifecycle_and_assignment():
    ed = _make_token_client("pg_editor", "editor")
    p1, p2 = _project(ed, "PG Porto Kombinationen"), _project(ed, "PG Porto Grenzwerte Gewicht")
    g = ed.post("/api/project-groups", json={"name": "  US-102 Porto "})
    assert g.status_code == 201 and g.json()["name"] == "US-102 Porto"
    gid = g.json()["id"]
    assert ed.post("/api/project-groups", json={"name": "us-102 porto"}).status_code == 409

    r = ed.post("/api/project-groups/assign", json={"project_ids": [p1, p2], "group_id": gid})
    assert r.status_code == 200, r.text
    groups = ed.get("/api/project-groups").json()
    assert [(x["name"], x["project_ids"]) for x in groups] == [("US-102 Porto", [p1, p2])]
    listed = {p["id"]: p["group_id"] for p in ed.get("/api/projects").json()}
    assert listed[p1] == gid and listed[p2] == gid

    assert ed.put(f"/api/project-groups/{gid}", json={"name": "US-102"}).json()["name"] == "US-102"
    # Herausnehmen
    ed.post("/api/project-groups/assign", json={"project_ids": [p2], "group_id": None})
    assert ed.get("/api/project-groups").json()[0]["project_ids"] == [p1]
    # Aufloesen laesst die Projekte bestehen
    assert ed.delete(f"/api/project-groups/{gid}").status_code == 204
    assert ed.get("/api/project-groups").json() == []
    listed = {p["id"]: p["group_id"] for p in ed.get("/api/projects").json()}
    assert listed[p1] is None and p2 in listed


def test_visibility_and_rights():
    owner = _make_token_client("pg_owner", "editor")
    other = _make_token_client("pg_other", "editor")
    viewer = _make_token_client("pg_viewer", "viewer")
    pid = _project(owner, "PG Geheim")
    gid = owner.post("/api/project-groups", json={"name": "PG-Gruppe"}).json()["id"]
    owner.post("/api/project-groups/assign", json={"project_ids": [pid], "group_id": gid})
    # Wer kein Projekt der Gruppe sieht, sieht die Gruppe nicht
    assert other.get("/api/project-groups").json() == []
    assert other.put(f"/api/project-groups/{gid}", json={"name": "X"}).status_code == 404
    assert other.post("/api/project-groups/assign", json={"project_ids": [pid], "group_id": None}).status_code == 403
    assert viewer.post("/api/project-groups", json={"name": "V"}).status_code == 403
    # Admin sieht alles
    admin = _make_token_client("pg_admin", "admin")
    assert [g["name"] for g in admin.get("/api/project-groups").json()] == ["PG-Gruppe"]
    # Fremde Gruppe, in der man ein eigenes Projekt hat: sichtbar, aber nicht aufloesbar ohne Schreibrecht auf alle
    mine = _project(other, "PG Eigenes")
    admin.post("/api/project-groups/assign", json={"project_ids": [mine], "group_id": gid})
    seen = other.get("/api/project-groups").json()
    assert [(g["name"], g["project_ids"]) for g in seen] == [("PG-Gruppe", [mine])]
    assert other.delete(f"/api/project-groups/{gid}").status_code == 403


def test_archive_file_keeps_group():
    ed = _make_token_client("pg_editor", "editor")
    pid = _project(ed, "PG Archiv")
    gid = ed.post("/api/project-groups", json={"name": "PG Story"}).json()["id"]
    ed.post("/api/project-groups/assign", json={"project_ids": [pid], "group_id": gid})
    data = ed.get(f"/api/projects/{pid}/archive-file").content
    assert ed.delete(f"/api/projects/{pid}?force=true").status_code == 200
    ed.delete(f"/api/project-groups/{gid}")
    r = ed.post("/api/projects/import-archive", files={"file": ("a.zip", io.BytesIO(data), "application/zip")})
    assert r.status_code == 200, r.text
    zipfile.ZipFile(io.BytesIO(data))  # gueltige Archivdatei
    groups = ed.get("/api/project-groups").json()
    assert [g["name"] for g in groups] == ["PG Story"] and len(groups[0]["project_ids"]) == 1
