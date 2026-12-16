"""Objektrechte: Reviews, Analysen und Story-Splits (Aendern/Loeschen nur Ersteller oder Admin)."""
import sys

import pytest


def _client(username: str, role: str):
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client(username, role)


@pytest.fixture
def owner():
    return _client("obj_owner", "editor")


@pytest.fixture
def other():
    return _client("obj_other", "editor")


@pytest.fixture
def viewer():
    return _client("obj_viewer", "viewer")


@pytest.fixture
def admin():
    return _client("obj_admin", "admin")


def _code(resp) -> str:
    body = resp.json()
    detail = body.get("detail")
    return detail.get("code") if isinstance(detail, dict) else body.get("code")


# ---------------------------------------------------------------------------
# Reviews
# ---------------------------------------------------------------------------

def _review(client) -> int:
    r = client.post("/api/reviews/sessions", json={"title": "Vertraulich", "language": "de"})
    assert r.status_code == 201
    return r.json()["id"]


def test_review_foreign_editor_cannot_change(owner, other):
    rid = _review(owner)
    r = other.put(f"/api/reviews/sessions/{rid}", json={"title": "fremd", "language": "de"})
    assert r.status_code == 403
    assert _code(r) == "review_change_forbidden"
    assert owner.get(f"/api/reviews/sessions/{rid}").json()["title"] == "Vertraulich"


def test_review_owner_and_admin_can_change(owner, admin):
    rid = _review(owner)
    assert owner.put(f"/api/reviews/sessions/{rid}", json={"title": "Neu", "language": "de"}).status_code == 200
    assert admin.put(f"/api/reviews/sessions/{rid}", json={"title": "Admin", "language": "de"}).status_code == 200


def test_review_viewer_still_reads(owner, viewer):
    rid = _review(owner)
    assert viewer.get(f"/api/reviews/sessions/{rid}").status_code == 200


# ---------------------------------------------------------------------------
# Analysen
# ---------------------------------------------------------------------------

def _analysis(client) -> int:
    r = client.post("/api/ai/analyses", json={"title": "Porto", "language": "de"})
    assert r.status_code == 201
    return r.json()["id"]


def test_analysis_foreign_editor_cannot_change(owner, other):
    aid = _analysis(owner)
    r = other.put(f"/api/ai/analyses/{aid}", json={"title": "fremd", "language": "de"})
    assert r.status_code == 403
    assert _code(r) == "analysis_change_forbidden"
    assert owner.get(f"/api/ai/analyses/{aid}").json()["title"] == "Porto"


def test_analysis_owner_and_admin_can_change(owner, admin):
    aid = _analysis(owner)
    assert owner.put(f"/api/ai/analyses/{aid}", json={"title": "Neu", "language": "de"}).status_code == 200
    assert admin.put(f"/api/ai/analyses/{aid}", json={"title": "Admin", "language": "de"}).status_code == 200


# ---------------------------------------------------------------------------
# Story-Splits
# ---------------------------------------------------------------------------

def _split(client) -> int:
    r = client.post("/api/reviews/splits", json={"title": "Story", "text": "Als Kunde moechte ich bestellen."})
    assert r.status_code == 201
    return r.json()["id"]


def test_split_foreign_editor_cannot_change_or_delete(owner, other):
    sid = _split(owner)
    r = other.put(f"/api/reviews/splits/{sid}", json={"title": "fremd"})
    assert r.status_code == 403
    assert _code(r) == "split_change_forbidden"
    r = other.delete(f"/api/reviews/splits/{sid}")
    assert r.status_code == 403
    assert _code(r) == "split_delete_forbidden"
    assert owner.get(f"/api/reviews/splits/{sid}").status_code == 200


def test_split_owner_and_admin_can_change_and_delete(owner, admin):
    sid = _split(owner)
    assert owner.put(f"/api/reviews/splits/{sid}", json={"title": "Neu"}).status_code == 200
    assert admin.put(f"/api/reviews/splits/{sid}", json={"title": "Admin"}).status_code == 200
    assert admin.delete(f"/api/reviews/splits/{sid}").status_code == 204
    sid = _split(owner)
    assert owner.delete(f"/api/reviews/splits/{sid}").status_code == 204
