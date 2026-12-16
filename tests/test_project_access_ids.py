"""Projektfreigaben (REQ-4023): IDs in jeder Schreibweise pruefen.

Die Freigabepruefung und die Endpunkte muessen eine ID gleich lesen. Schreibweisen, die nur der
Endpunkt versteht (z. B. "6.0"), duerfen die Pruefung nicht ueberspringen: im Zweifel ablehnen.
"""
import pytest

from app import models
from app.main import app
from app.project_access import _GLOBAL_PREFIXES, _PARAMS
from conftest import _make_token_client

# Pydantic liest alle als dieselbe ganze Zahl
SPELLINGS = ["{}.0", "{}.00", "%2B{}", "%20{}", "{}%20", "{}_0"]
UNREADABLE = ["abc", "1e0", "{}.5", "%D9%A1"]


@pytest.fixture
def foreign(db_session):
    """Projekt mit Kategorie und Anhang, auf das der Nutzer "fremd" keine Freigabe hat."""
    project = models.Project(name="S-01 fremdes Projekt")
    db_session.add(project)
    db_session.flush()
    category = models.Category(project_id=project.id, name="Vertraulich")
    attachment = models.ProjectAttachment(project_id=project.id, filename="g.txt", content_type="text/plain",
                                          size=6, data=b"geheim")
    db_session.add_all([category, attachment])
    db_session.commit()
    return {"pid": project.id, "cid": category.id, "aid": attachment.id}


@pytest.fixture
def outsider():
    return _make_token_client("fremd", "editor")


def _protected_routes():
    """Alle Routen mit projektbezogenem Pfadparameter (aus dem OpenAPI-Schema)."""
    out = []
    for path, operations in app.openapi()["paths"].items():
        if path.startswith(_GLOBAL_PREFIXES) or not any(f"{{{p}}}" in path for p in _PARAMS):
            continue
        out += [(method.upper(), path) for method in operations]
    return sorted(out)


def test_every_project_route_rejects_ambiguous_ids(outsider, foreign):
    routes = _protected_routes()
    assert len(routes) > 100
    open_routes = []
    for method, path in routes:
        url = path
        for name in _PARAMS:
            url = url.replace(f"{{{name}}}", f"{foreign.get(name, foreign['pid'])}.0")
        url = url.replace("{user_id}", "1").replace("{fmt}", "csv").replace("{format}", "csv")
        r = outsider.request(method, url)
        if r.status_code != 422 or r.json().get("code") != "invalid_id":
            open_routes.append((method, path, r.status_code))
    assert open_routes == []


@pytest.mark.parametrize("spelling", SPELLINGS + UNREADABLE)
def test_outsider_cannot_read_with_other_id_spelling(outsider, foreign, spelling):
    r = outsider.get(f"/api/projects/{spelling.format(foreign['pid'])}/categories")
    assert r.status_code == 422, r.text


@pytest.mark.parametrize("endpoint", ["generate", "validate", "collapse", "constraints"])
@pytest.mark.parametrize("make_id", [lambda i: f"{i}.0", lambda i: f" {i}", lambda i: float(i), lambda i: None],
                         ids=["text-dezimal", "text-leerzeichen", "kommazahl", "null"])
def test_body_project_id_is_rejected(outsider, foreign, endpoint, make_id):
    r = outsider.post(f"/api/decision-table/{endpoint}", json={
        "project_id": make_id(foreign["pid"]), "constraint_type": "E", "targets": [1, 2]})
    assert r.status_code == 422, r.text


def test_outsider_cannot_join_or_delete(outsider, foreign, db_session):
    me = outsider.get("/auth/me").json()["user_id"]
    pid = foreign["pid"]
    assert outsider.post(f"/api/sharing/project/{pid}.0/members", json={"user_id": me, "role": "editor"}).status_code == 422
    assert outsider.delete(f"/api/projects/{pid}.0?force=true").status_code == 422
    db_session.expire_all()
    assert db_session.get(models.Project, pid) is not None
    assert db_session.query(models.ProjectMembership).filter_by(project_id=pid, user_id=me).count() == 0


def test_plain_ids_still_work(outsider, foreign, admin_client):
    pid = foreign["pid"]
    assert outsider.get(f"/api/projects/{pid}/categories").status_code == 404
    assert admin_client.get(f"/api/projects/{pid}/categories").status_code == 200
    for value in (pid, str(pid)):   # Zahl und Ziffernfolge bleiben im Body erlaubt
        assert admin_client.post("/api/decision-table/generate", json={"project_id": value}).status_code == 200


def test_message_is_localized(outsider, foreign):
    r = outsider.get(f"/api/projects/{foreign['pid']}.0/categories", headers={"Accept-Language": "en"})
    assert r.json() == {"detail": "Invalid ID", "code": "invalid_id"}
