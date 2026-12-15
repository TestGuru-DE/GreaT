"""Projektinformationen (ISTQB-Testplan / ISO 29119-3) und Dateianhaenge.

Angaben werden gespeichert, validiert, mit Modelldatei und Datensicherung weitergegeben;
Anhaenge gehen nur in die Datensicherung (die Modelldatei listet sie nur auf).
"""
import io
import json
import zipfile

import pytest
import yaml

from app import models
from app.database import SessionLocal

INFO = {
    "description": "# Portoberechnung\n\nPrueft die **Portostufen**.",
    "test_object": "Shop-Backend",
    "test_object_version": "2.4.1",
    "objectives": "Alle Portostufen korrekt",
    "scope_in": "Inland, EU",
    "scope_out": "Express",
    "assumptions": "Tarife Stand 2026",
    "requirements": [{"id": "SHOP-123", "title": "Porto nach Gewicht", "link": "https://jira.example.com/browse/SHOP-123"}],
    "env_hardware": "Testserver",
    "env_software": "Chrome 140",
    "env_network": "VPN",
    "env_test_data": "Testkunden 1-10",
    "stakeholders": [{"name": "Erika Muster", "role": "Testmanagerin", "contact": "erika@example.com"}],
    "entry_criteria": "Build gruen",
    "exit_criteria": "Alle Fokus-Testfaelle bestanden",
    "risks": [{"risk": "Tarifaenderung", "level": "high", "mitigation": "Tarife frueh pruefen"}],
}


@pytest.fixture
def pid():
    db = SessionLocal()
    p = models.Project(name="Infoprojekt")
    db.add(p)
    db.flush()
    c = models.Category(project_id=p.id, name="Zone", order_index=0)
    db.add(c)
    db.flush()
    db.add(models.Value(category_id=c.id, value="EU", order_index=0))
    db.commit()
    pid = p.id
    db.close()
    return pid


def test_empty_info_and_limits(auth_client, pid):
    r = auth_client.get(f"/api/projects/{pid}/info")
    assert r.status_code == 200
    body = r.json()
    assert body["info"]["description"] == "" and body["info"]["requirements"] == []
    assert body["attachments"] == []
    assert body["max_attachment_bytes"] == 10 * 1024 * 1024


def test_save_and_load_info(auth_client, pid):
    r = auth_client.put(f"/api/projects/{pid}/info", json=INFO)
    assert r.status_code == 200, r.text
    assert auth_client.get(f"/api/v1/projects/{pid}/info").json()["info"] == INFO


@pytest.mark.parametrize("bad", [
    {"requirements": [{"id": "X", "link": "javascript:alert(1)"}]},
    {"test_object": "zwei\nZeilen"},
    {"risks": [{"risk": "x", "level": "kritisch"}]},
    {"unbekannt": 1},
])
def test_invalid_info_rejected(auth_client, pid, bad):
    assert auth_client.put(f"/api/projects/{pid}/info", json=bad).status_code == 422


def test_viewer_cannot_change(pid):
    from tests.conftest import _make_token_client
    viewer = _make_token_client("infoviewer", "viewer")
    from app.models.auth import User
    from app.project_access import grant
    db = SessionLocal()
    try:
        grant(db, pid, db.query(User).filter_by(username="infoviewer").one().id, "viewer")
        db.commit()
    finally:
        db.close()
    assert viewer.get(f"/api/projects/{pid}/info").status_code == 200
    assert viewer.put(f"/api/projects/{pid}/info", json=INFO).status_code == 403
    assert viewer.post(f"/api/projects/{pid}/attachments",
                       files={"file": ("a.txt", b"x", "text/plain")}).status_code == 403


def test_attachment_upload_download_delete(auth_client, pid):
    r = auth_client.post(f"/api/projects/{pid}/attachments",
                         files={"file": ("../Spezifikation Ä.pdf", b"%PDF-1.4 test", "application/pdf")})
    assert r.status_code == 201, r.text
    att = r.json()
    assert att["filename"] == "Spezifikation Ä.pdf" and att["size"] == 13
    d = auth_client.get(f"/api/projects/{pid}/attachments/{att['id']}")
    assert d.status_code == 200 and d.content == b"%PDF-1.4 test"
    assert d.headers["content-type"] == "application/pdf"
    assert d.headers["content-disposition"].startswith("attachment;")
    assert d.headers["x-content-type-options"] == "nosniff"
    assert [a["id"] for a in auth_client.get(f"/api/projects/{pid}/info").json()["attachments"]] == [att["id"]]
    assert auth_client.delete(f"/api/projects/{pid}/attachments/{att['id']}").status_code == 200
    assert auth_client.get(f"/api/projects/{pid}/attachments/{att['id']}").status_code == 404


def test_html_attachment_is_served_as_binary(auth_client, pid):
    r = auth_client.post(f"/api/projects/{pid}/attachments",
                         files={"file": ("x.html", b"<script>alert(1)</script>", "text/html")})
    d = auth_client.get(f"/api/projects/{pid}/attachments/{r.json()['id']}")
    assert d.headers["content-type"] == "application/octet-stream"


def test_attachment_limit_and_empty_file(auth_client, pid, monkeypatch):
    monkeypatch.setenv("GREAT_MAX_ATTACHMENT_MB", "1")
    big = b"x" * (1024 * 1024 + 1)
    r = auth_client.post(f"/api/projects/{pid}/attachments", files={"file": ("gross.bin", big, "application/octet-stream")})
    assert r.status_code == 413
    assert r.json()["code"] == "attachment_too_large"
    r = auth_client.post(f"/api/projects/{pid}/attachments", files={"file": ("leer.txt", b"", "text/plain")})
    assert r.status_code == 400


def test_attachment_of_other_project_not_found(auth_client, pid):
    att = auth_client.post(f"/api/projects/{pid}/attachments", files={"file": ("a.txt", b"a", "text/plain")}).json()
    other = auth_client.post("/api/projects", json={"name": "Anderes Projekt"}).json()["id"]
    assert auth_client.get(f"/api/projects/{other}/attachments/{att['id']}").status_code == 404
    assert auth_client.delete(f"/api/projects/{other}/attachments/{att['id']}").status_code == 404


def test_project_delete_removes_attachments(auth_client, pid):
    auth_client.post(f"/api/projects/{pid}/attachments", files={"file": ("a.txt", b"a", "text/plain")})
    assert auth_client.delete(f"/api/projects/{pid}").status_code == 200
    db = SessionLocal()
    try:
        assert db.query(models.ProjectAttachment).filter_by(project_id=pid).count() == 0
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Modelldatei
# ---------------------------------------------------------------------------

def test_model_file_contains_info_and_lists_attachments(admin_client, pid):
    admin_client.put(f"/api/projects/{pid}/info", json=INFO)
    admin_client.post(f"/api/projects/{pid}/attachments", files={"file": ("spec.pdf", b"PDF", "application/pdf")})
    text = admin_client.get(f"/api/v1/projects/{pid}/model?format=yaml").text
    data = yaml.safe_load(text)
    assert data["projectInfo"]["testObject"] == "Shop-Backend"
    assert data["projectInfo"]["requirements"][0]["id"] == "SHOP-123"
    assert data["attachments"] == [{"filename": "spec.pdf", "contentType": "application/pdf", "size": 3}]
    assert "PDF" not in json.dumps(data["attachments"]).replace("application/pdf", "").replace("spec.pdf", "")

    # Import als neues Projekt: Informationen kommen mit, Anhaenge nicht
    r = admin_client.post("/api/v1/projects/import-model", content=text, headers={"Content-Type": "text/yaml"})
    assert r.status_code in (200, 201), r.text
    new_id = r.json()["projectId"]
    got = admin_client.get(f"/api/projects/{new_id}/info").json()
    assert got["info"] == INFO
    assert got["attachments"] == []


def test_model_file_without_info_unchanged(admin_client, pid):
    data = yaml.safe_load(admin_client.get(f"/api/v1/projects/{pid}/model?format=yaml").text)
    assert "projectInfo" not in data and "attachments" not in data


def test_model_update_keeps_info_for_old_files(admin_client, pid):
    admin_client.put(f"/api/projects/{pid}/info", json=INFO)
    data = yaml.safe_load(admin_client.get(f"/api/v1/projects/{pid}/model?format=yaml").text)
    data.pop("projectInfo")
    data.pop("attachments", None)
    assert admin_client.put(f"/api/v1/projects/{pid}/model", json=data).status_code == 200
    assert admin_client.get(f"/api/projects/{pid}/info").json()["info"] == INFO
    data["projectInfo"] = {"testObject": "Neu"}
    assert admin_client.put(f"/api/v1/projects/{pid}/model", json=data).status_code == 200
    info = admin_client.get(f"/api/projects/{pid}/info").json()["info"]
    assert info["test_object"] == "Neu" and info["requirements"] == []


# ---------------------------------------------------------------------------
# Datensicherung
# ---------------------------------------------------------------------------

def _restore(admin_client, content: bytes, password: str | None = None):
    data = {"password": password} if password else {}
    data["current_password"] = "testpass123"  # Wiederherstellen nur mit Passwort-Bestaetigung
    return admin_client.post("/api/backup/restore", files={"file": ("b.zip", content, "application/zip")}, data=data)


def _restored_project(admin_client, name: str) -> int:
    return next(p["id"] for p in admin_client.get("/api/projects").json() if p["name"] == name)


@pytest.mark.parametrize("password", [None, "Geheim-123!"])
def test_backup_roundtrip_with_attachments(admin_client, pid, password):
    admin_client.put(f"/api/projects/{pid}/info", json=INFO)
    payload = bytes(range(256)) * 10
    admin_client.post(f"/api/projects/{pid}/attachments", files={"file": ("daten.bin", payload, "application/octet-stream")})
    if password:
        r = admin_client.post("/api/backup", json={"password": password})
    else:
        r = admin_client.get("/api/backup")
    assert r.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        names = zf.namelist()
        if password:
            assert "attachments/1.enc" in names and zf.read("attachments/1.enc") != payload
        else:
            assert zf.read("attachments/1") == payload
            backup = json.loads(zf.read("backup.json"))
            proj = next(p for p in backup["projects"] if p["name"] == "Infoprojekt")
            assert proj["info"]["test_object"] == "Shop-Backend"
            assert proj["attachments"] == [{"filename": "daten.bin", "content_type": "application/octet-stream",
                                            "size": len(payload), "file": "attachments/1"}]
    assert _restore(admin_client, r.content, password).status_code == 200, r.text
    new_id = _restored_project(admin_client, "Infoprojekt_restored_1")
    got = admin_client.get(f"/api/projects/{new_id}/info").json()
    assert got["info"] == INFO
    assert [(a["filename"], a["size"]) for a in got["attachments"]] == [("daten.bin", len(payload))]
    assert admin_client.get(f"/api/projects/{new_id}/attachments/{got['attachments'][0]['id']}").content == payload


def test_old_backup_without_info_restores(admin_client, pid):
    r = admin_client.get("/api/backup")
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(r.content)) as src, zipfile.ZipFile(buf, "w") as dst:
        backup = json.loads(src.read("backup.json"))
        for p in backup["projects"]:
            p.pop("info", None)
            p.pop("attachments", None)
        dst.writestr("backup.json", json.dumps(backup))
    assert _restore(admin_client, buf.getvalue()).status_code == 200
    new_id = _restored_project(admin_client, "Infoprojekt_restored_1")
    assert admin_client.get(f"/api/projects/{new_id}/info").json()["info"]["description"] == ""
