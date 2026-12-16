"""API-Tokens: Reviews nur in der Oberflaeche; Scopes passend zur Rolle des Besitzers."""
import sys

from fastapi.testclient import TestClient

from app.api_token_service import create_api_token
from app.database import SessionLocal
from app.main import app
from app.models.auth import User


def _client(username: str, role: str):
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client(username, role)


def _token_for(username: str, role: str, scopes) -> str:
    _client(username, role)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        raw, _ = create_api_token(db, user, "ci", scopes, days=30)
        return raw
    finally:
        db.close()


def test_api_token_blocked_on_reviews_and_splits():
    raw = _token_for("tok_admin", "admin", ["projects:read"])
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {raw}"}
    for path in ("/api/reviews/sessions", "/api/v1/reviews/sessions", "/api/reviews/splits",
                 "/api/reviews/lists?kind=badword"):
        r = client.get(path, headers=headers)
        assert r.status_code == 403, path
        assert r.headers.get("X-Error-Code") == "api_token_blocked_endpoint"


def test_ui_session_still_reads_reviews():
    assert _client("tok_ui", "editor").get("/api/reviews/sessions").status_code == 200


def test_viewer_cannot_create_write_scopes():
    viewer = _client("tok_viewer", "viewer")
    r = viewer.post("/api/v1/api-tokens/", json={"name": "ci", "scopes": ["projects:write", "generate"]})
    assert r.status_code == 403
    assert r.json()["code"] == "api_token_scope_role"
    r = viewer.post("/api/v1/api-tokens/", json={"name": "ci", "scopes": ["projects:read", "export", "models:read"]})
    assert r.status_code == 201


def test_editor_may_create_write_scopes():
    editor = _client("tok_editor", "editor")
    r = editor.post("/api/v1/api-tokens/", json={"name": "ci", "scopes": ["projects:write", "models:write", "generate"]})
    assert r.status_code == 201
