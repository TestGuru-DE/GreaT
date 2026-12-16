"""Projektfreigaben: Ersteller schuetzen; Beispielprojekte gemeinsam nutzen, ohne sie fuer alle zu veraendern."""
import itertools
import sys

import pytest

from app.database import SessionLocal
from app import models

_counter = itertools.count()


def _client(username: str, role: str):
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client(username, role)


def _uid(username: str) -> int:
    db = SessionLocal()
    try:
        return db.query(models.User).filter(models.User.username == username).first().id
    finally:
        db.close()


@pytest.fixture
def team():
    owner = _client("shr_owner", "editor")
    co = _client("shr_coeditor", "editor")
    reader = _client("shr_reader", "viewer")
    pid = owner.post("/api/projects", json={"name": f"Teamprojekt-{next(_counter)}"}).json()["id"]
    assert owner.post(f"/api/sharing/project/{pid}/members",
                      json={"user_id": _uid("shr_coeditor"), "role": "editor"}).status_code == 201
    assert owner.post(f"/api/sharing/project/{pid}/members",
                      json={"user_id": _uid("shr_reader"), "role": "viewer"}).status_code == 201
    return pid, owner, co, reader


def test_coeditor_cannot_remove_or_downgrade_creator(team):
    pid, owner, co, _ = team
    r = co.delete(f"/api/sharing/project/{pid}/members/{_uid('shr_owner')}")
    assert r.status_code == 403
    assert r.json()["code"] == "project_owner_only"
    r = co.patch(f"/api/sharing/project/{pid}/members/{_uid('shr_owner')}", json={"role": "viewer"})
    assert r.status_code == 403
    assert owner.get(f"/api/projects/{pid}/categories").status_code == 200


def test_coeditor_manages_viewers_and_leaves(team):
    pid, _, co, _ = team
    reader_id = _uid("shr_reader")
    assert co.patch(f"/api/sharing/project/{pid}/members/{reader_id}", json={"role": "editor"}).status_code == 200
    assert co.patch(f"/api/sharing/project/{pid}/members/{reader_id}", json={"role": "viewer"}).status_code == 403
    assert co.delete(f"/api/sharing/project/{pid}/members/{_uid('shr_coeditor')}").status_code == 200


def test_owner_and_admin_manage_everyone(team):
    pid, owner, _, _ = team
    assert owner.patch(f"/api/sharing/project/{pid}/members/{_uid('shr_coeditor')}",
                       json={"role": "viewer"}).status_code == 200
    assert owner.delete(f"/api/sharing/project/{pid}/members/{_uid('shr_coeditor')}").status_code == 200
    admin = _client("shr_admin", "admin")
    assert admin.delete(f"/api/sharing/project/{pid}/members/{_uid('shr_owner')}").status_code == 200


# ---------------------------------------------------------------------------
# Beispielprojekte
# ---------------------------------------------------------------------------

def _example_id() -> int:
    db = SessionLocal()
    try:
        return db.query(models.Project).filter(models.Project.is_example == True).first().id  # noqa: E712
    finally:
        db.close()


@pytest.fixture
def example_editor():
    admin = _client("ex_admin", "admin")
    for name in ("ex_editor", "ex_other"):
        r = admin.post("/api/users/", json={"username": name, "password": "Sicher-Passwort-123!", "role": "editor"})
        assert r.status_code in (200, 201), r.text
    return _client("ex_editor", "editor")


def test_example_rename_archive_and_sharing_admin_only(example_editor):
    pid = _example_id()
    assert pid in [p["id"] for p in example_editor.get("/api/projects").json()]
    r = example_editor.put(f"/api/projects/{pid}", json={"name": "Umbenannt"})
    assert r.status_code == 403
    assert r.json()["code"] == "example_project_admin_only"
    assert example_editor.post(f"/api/projects/{pid}/archive").status_code == 403
    assert example_editor.post(f"/api/sharing/project/{pid}/members",
                               json={"user_id": _uid("ex_other"), "role": "editor"}).status_code == 403


def test_example_members_list_shows_only_own_entry(example_editor):
    pid = _example_id()
    members = example_editor.get(f"/api/sharing/project/{pid}/members").json()
    assert [m["username"] for m in members] == ["ex_editor"]


def test_example_delete_by_editor_only_hides_it(example_editor):
    pid = _example_id()
    assert example_editor.delete(f"/api/projects/{pid}?force=true").status_code == 200
    db = SessionLocal()
    try:
        assert db.get(models.Project, pid) is not None
    finally:
        db.close()
    assert pid not in [p["id"] for p in example_editor.get("/api/projects").json()]


def test_example_content_still_editable(example_editor):
    pid = _example_id()
    r = example_editor.post(f"/api/projects/{pid}/categories", json={"name": f"Neu-{next(_counter)}", "order_index": 99})
    assert r.status_code == 200
