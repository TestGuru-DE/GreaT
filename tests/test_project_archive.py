"""Projekte archivieren: Archivstatus in der App und vollstaendige Archivdatei je Projekt."""
import io
import json
import zipfile

import pytest

from app import models
from app.database import SessionLocal


def _make_token_client(username: str, role: str):
    """Angemeldeter Testnutzer ohne automatische Projektfreigaben."""
    from fastapi.testclient import TestClient
    from app.auth_utils import create_access_token
    from app.main import app
    from app.models.auth import User
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        if user is None:
            user = User(username=username, role=role)
            db.add(user)
        user.role, user.is_active, user.default_password_active, user.token_version = role, True, False, 0
        user.set_password("testpass123")
        db.commit()
        token = create_access_token(user.id, user.username, user.role, user.token_version)
    finally:
        db.close()
    client = TestClient(app)
    client.cookies.set("access_token", token)
    return client

NAME = "Archivprojekt"


@pytest.fixture
def pid(auth_client):
    db = SessionLocal()
    p = models.Project(name=NAME, info_json=json.dumps({"description": "Zum Archivieren"}))
    db.add(p)
    db.flush()
    cat_ids = {}
    for i, (cat, vals) in enumerate({"Zahlung": ["Rechnung", "PayPal", "Karte"], "Menge": ["1", "10", "0"]}.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        cat_ids[cat] = c.id
        for j, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j, allowed=v != "0", risk_weight=j + 1))
    db.add(models.ProjectAttachment(project_id=p.id, filename="spez.txt", content_type="text/plain",
                                    size=5, data=b"Hallo"))
    seed = models.SeedSet(project_id=p.id, name="Pflichtfaelle")
    db.add(seed)
    db.flush()
    db.add(models.SeedCase(seed_set_id=seed.id, order_index=0, assignment_json=json.dumps({"Zahlung": "Karte"})))
    db.add(models.Rule(project_id=p.id, type="exclude", if_category_id=cat_ids["Zahlung"], if_value="Rechnung",
                       then_category_id=cat_ids["Menge"], then_value="10"))
    db.commit()
    pid = p.id
    db.close()
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "pairwise"})
    assert r.status_code == 200, r.text
    return pid


def _names(client, archived=False):
    r = client.get("/api/projects", params={"archived": archived} if archived else None)
    assert r.status_code == 200
    return [p["name"] for p in r.json()]


def test_archive_hides_project_and_makes_it_read_only(auth_client, pid):
    r = auth_client.post(f"/api/projects/{pid}/archive")
    assert r.status_code == 200 and r.json()["archived_at"]
    assert NAME not in _names(auth_client)
    assert NAME in _names(auth_client, archived=True)
    # Lesen geht, Aendern nicht
    assert auth_client.get(f"/api/projects/{pid}/categories").status_code == 200
    r = auth_client.post(f"/api/projects/{pid}/categories", json={"name": "Neu"})
    assert r.status_code == 409
    assert auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "each"}).status_code == 409
    # Englische Meldung
    r = auth_client.post(f"/api/projects/{pid}/categories", json={"name": "Neu"}, headers={"Accept-Language": "en"})
    assert "archived" in json.dumps(r.json())
    # Wiederherstellen
    r = auth_client.post(f"/api/projects/{pid}/unarchive")
    assert r.status_code == 200 and r.json()["archived_at"] is None
    assert NAME in _names(auth_client)
    assert auth_client.post(f"/api/projects/{pid}/categories", json={"name": "Neu"}).status_code in (200, 201)


def test_archived_project_can_be_deleted(auth_client, pid):
    auth_client.post(f"/api/projects/{pid}/archive")
    assert auth_client.delete(f"/api/projects/{pid}", params={"force": True}).status_code == 200
    assert NAME not in _names(auth_client, archived=True)


def test_rights_like_delete(auth_client, pid):
    viewer = _make_token_client("archivleser", "viewer")
    stranger = _make_token_client("archivfremd", "editor")
    db = SessionLocal()
    from app.project_access import grant
    from app.models.auth import User
    user = db.query(User).filter(User.username == "archivleser").first()
    grant(db, pid, user.id, "viewer")
    db.commit()
    db.close()
    assert viewer.post(f"/api/projects/{pid}/archive").status_code == 403
    assert viewer.get(f"/api/projects/{pid}/archive-file").status_code == 403
    assert stranger.post(f"/api/projects/{pid}/archive").status_code == 404
    assert stranger.get(f"/api/projects/{pid}/archive-file").status_code == 404
    assert viewer.post("/api/projects/import-archive",
                       files={"file": ("a.zip", b"x", "application/zip")}).status_code == 403


def _snapshot(client, pid):
    cats = client.get(f"/api/projects/{pid}/categories").json()
    values = {c["name"]: sorted((v["value"], v["allowed"], v["risk_weight"])
                                for v in client.get(f"/api/categories/{c['id']}/values").json())
              for c in cats}
    rules = sorted((r["type"], r["if_value"], r["then_value"]) for r in client.get(f"/api/projects/{pid}/rules").json())
    gens = client.get(f"/api/projects/{pid}/generations").json()
    tcs = [sorted(json.dumps(t["assignments"], sort_keys=True)
                  for t in client.get(f"/api/generations/{g['id']}/testcases").json()["testcases"]) for g in gens]
    seeds = [s["name"] for s in client.get(f"/api/projects/{pid}/seed-sets").json()["seed_sets"]]
    atts = [a["filename"] for a in client.get(f"/api/projects/{pid}/info").json().get("attachments", [])]
    return values, rules, tcs, seeds, atts


def test_archive_file_roundtrip_is_lossless(auth_client, pid):
    before = _snapshot(auth_client, pid)
    r = auth_client.get(f"/api/projects/{pid}/archive-file")
    assert r.status_code == 200
    assert "Archivprojekt.great-archiv.zip" in r.headers["content-disposition"]
    content = r.content
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        data = json.loads(zf.read("backup.json"))
        assert data["kind"] == "project-archive" and len(data["projects"]) == 1
        assert data["projects"][0]["dataclasses"] == [] and data["projects"][0]["data_nodes"] == []
    # Projekt loeschen und aus der Datei wiederherstellen
    assert auth_client.delete(f"/api/projects/{pid}", params={"force": True}).status_code == 200
    r = auth_client.post("/api/projects/import-archive",
                         files={"file": ("Archivprojekt.great-archiv.zip", content, "application/zip")})
    assert r.status_code == 200, r.text
    assert r.json()["projectName"] == NAME and r.json()["renamed"] is False
    new_pid = r.json()["projectId"]
    assert _snapshot(auth_client, new_pid) == before
    # Anhang mit Inhalt
    att = auth_client.get(f"/api/projects/{new_pid}/info").json()["attachments"][0]
    assert auth_client.get(f"/api/projects/{new_pid}/attachments/{att['id']}").content == b"Hallo"


def test_import_renames_on_conflict_and_is_active(auth_client, pid):
    auth_client.post(f"/api/projects/{pid}/archive")
    content = auth_client.get(f"/api/projects/{pid}/archive-file").content
    r = auth_client.post("/api/projects/import-archive", files={"file": ("a.zip", content, "application/zip")})
    assert r.status_code == 200, r.text
    assert r.json()["projectName"] == f"{NAME} (wiederhergestellt)" and r.json()["renamed"] is True
    r2 = auth_client.post("/api/projects/import-archive", files={"file": ("a.zip", content, "application/zip")})
    assert r2.json()["projectName"] == f"{NAME} (wiederhergestellt 2)"
    # importiert = aktiv
    assert f"{NAME} (wiederhergestellt)" in _names(auth_client)


@pytest.mark.parametrize("content", [
    b"kein zip",
    None,  # ZIP ohne backup.json
    "two",  # Komplettsicherung mit zwei Projekten
])
def test_import_rejects_invalid_files(auth_client, content):
    if content is None or content == "two":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            if content is None:
                zf.writestr("../../evil.txt", "x")
            else:
                zf.writestr("backup.json", json.dumps({"version": "2.0", "exported_at": "x",
                                                       "projects": [{"name": "A"}, {"name": "B"}]}))
        content = buf.getvalue()
    r = auth_client.post("/api/projects/import-archive", files={"file": ("a.zip", content, "application/zip")})
    assert r.status_code == 400
    assert "A" not in _names(auth_client)


def test_full_backup_keeps_archive_status_and_seed_sets(admin_client, pid):
    admin_client.post(f"/api/projects/{pid}/archive")
    r = admin_client.get("/api/backup")
    assert r.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        proj = next(p for p in json.loads(zf.read("backup.json"))["projects"] if p["name"] == NAME)
    assert proj["archived_at"] and proj["seed_sets"][0]["name"] == "Pflichtfaelle"
    assert "origin" in proj["generations"][0]["testcases"][0]


def test_snapshot_is_meaningful(auth_client, pid):
    values, rules, tcs, seeds, atts = _snapshot(auth_client, pid)
    assert len(values) == 2 and rules and tcs and tcs[0] and seeds == ["Pflichtfaelle"] and atts == ["spez.txt"]
