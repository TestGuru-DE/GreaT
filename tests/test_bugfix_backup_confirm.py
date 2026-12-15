"""Datensicherung: Wiederherstellen und Zuruecksetzen nur mit Passwort-Bestaetigung; Passwortregel fuer
verschluesselte Sicherungen; Sicherung vor Updates nur fuer den Besitzer lesbar."""
import io

from app.updater import core as updater_core

ADMIN_PASSWORD = "testpass123"  # Passwort der Fixture-Nutzer (conftest)


def _backup(admin_client) -> bytes:
    r = admin_client.get("/api/backup")
    assert r.status_code == 200
    return r.content


def test_restore_without_password_confirmation_rejected(admin_client):
    content = _backup(admin_client)
    r = admin_client.post("/api/backup/restore", files={"file": ("b.zip", io.BytesIO(content), "application/zip")})
    assert r.status_code == 403
    assert r.json()["code"] == "password_confirmation_required"


def test_restore_with_wrong_password_rejected(admin_client):
    content = _backup(admin_client)
    r = admin_client.post("/api/backup/restore", files={"file": ("b.zip", io.BytesIO(content), "application/zip")},
                          data={"current_password": "falsch-falsch"})
    assert r.status_code == 403


def test_restore_with_password_confirmation_works(admin_client):
    content = _backup(admin_client)
    r = admin_client.post("/api/backup/restore", files={"file": ("b.zip", io.BytesIO(content), "application/zip")},
                          data={"current_password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text


def test_reset_requires_password_confirmation(admin_client):
    r = admin_client.post("/api/backup/reset")
    assert r.status_code == 403
    assert r.json()["code"] == "password_confirmation_required"
    r = admin_client.post("/api/backup/reset", json={"current_password": "falsch-falsch"})
    assert r.status_code == 403


def test_reset_with_password_confirmation_works(admin_client):
    r = admin_client.post("/api/backup/reset", json={"current_password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text


def test_encrypted_backup_password_min_length(admin_client):
    r = admin_client.post("/api/backup", json={"password": ""})
    assert r.status_code == 422
    r = admin_client.post("/api/backup", json={"password": "kurz123"})
    assert r.status_code == 422
    r = admin_client.post("/api/backup", json={"password": "lang-genug"})
    assert r.status_code == 200


def test_update_backup_files_restricted(admin_client, tmp_path, monkeypatch, db_session):
    monkeypatch.setattr(updater_core, "BACKUPS_DIR", tmp_path)
    calls = []
    monkeypatch.setattr(updater_core, "_restrict_to_owner", lambda p: calls.append(p.name))
    info = updater_core.create_backup(db_session)
    assert info["files"]
    assert sorted(calls) == sorted(info["files"])
