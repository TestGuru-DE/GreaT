"""Sicherheits-Haertung: Projektfreigaben, CSRF, Security-Header, Anmeldung, Exporte und Eingabegrenzen.

Die Rechte-Matrix prueft ALLE Routen: Jede projektbezogene Route muss ohne Freigabe 404 liefern und
mit Lese-Freigabe keine Aenderung erlauben. Eine neue Route ohne Projektbezug muss in GLOBAL_ROUTES
eingetragen werden, sonst schlaegt der Test fehl (bewusste Entscheidung statt stiller Luecke).
"""
import io
import json
import re
import zipfile

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app import models
from app.database import SessionLocal
from app.main import app
from app.models.auth import User
from app.project_access import _PARAMS, grant
from tests.conftest import _make_token_client

# Routen ohne Projektbezug (global oder mit eigener Rechtepruefung)
GLOBAL_ROUTES = re.compile(
    r"^/api(/v1)?/("
    r"dataclasses|datanodes|users|api-tokens|admin/api-tokens|backup|updates|ai|reviews|strategies|project-groups|"
    r"projects$|projects/bulk-delete|projects/import-model|projects/import-archive|sharing/users"
    r")"
)
BODY_PROJECT_ROUTES = ("/decision-table/generate", "/decision-table/constraints", "/decision-table/collapse",
                       "/decision-table/validate")
READ_ONLY_POSTS = ("/testcases/check", "/constraints/validate", "/model/preview", "/decision-table/generate",
                   "/decision-table/validate", "/decision-table/collapse")


def _user_id(name):
    db = SessionLocal()
    try:
        return db.query(User).filter_by(username=name).one().id
    finally:
        db.close()


@pytest.fixture
def owned():
    """Projekt von "besitzerin" mit je einem Objekt jeder Art (fuer alle Pfadparameter)."""
    owner = _make_token_client("besitzerin", "editor")
    pid = owner.post("/api/projects", json={"name": "Fremdes Projekt"}).json()["id"]
    cid = owner.post(f"/api/projects/{pid}/categories", json={"name": "Zone"}).json()["id"]
    owner.post(f"/api/categories/{cid}/values", json={"value": "EU"})
    vid = owner.post(f"/api/categories/{cid}/values", json={"value": "Welt"}).json()["id"]
    cid2 = owner.post(f"/api/projects/{pid}/categories", json={"name": "Art"}).json()["id"]
    owner.post(f"/api/categories/{cid2}/values", json={"value": "Brief"})
    gid = owner.post(f"/api/projects/{pid}/generate", json={"strategy": "all"}).json()["generation_id"]
    tcid = owner.get(f"/api/generations/{gid}/testcases").json()["testcases"][0]["id"]
    rid = owner.post(f"/api/projects/{pid}/rules", json={
        "type": "exclude", "if_category_id": cid, "if_value": "EU", "then_category_id": cid2,
        "then_value": "Brief"}).json().get("id")
    ssid = owner.post(f"/api/projects/{pid}/seed-sets", json={"name": "S", "cases": []}).json().get("id")
    aid = owner.post(f"/api/projects/{pid}/attachments", files={"file": ("a.txt", b"x", "text/plain")}).json()["id"]
    # Wertreferenzierung: ein Aenderungssatz (Umbenennen, uebernehmen, Name wiederherstellen)
    owner.patch(f"/api/values/{vid}/rename", json={"value": "Welt-neu"})
    csid = owner.post(f"/api/projects/{pid}/value-updates/apply",
                      json={"items": [{"value_id": vid, "old_value": "Welt"}]}).json()["change_set_id"]
    owner.patch(f"/api/values/{vid}/rename", json={"value": "Welt"})
    db = SessionLocal()
    try:
        from app.models.decision_table_constraint import DecisionTableConstraint
        c = models.Constraint(project_id=pid, name="c", kind="forbid", expression_json="{}", is_valid=True)
        dtc = DecisionTableConstraint(project_id=pid, constraint_type="E", targets=[cid, cid2])
        db.add_all([c, dtc])
        db.commit()
        cons, dtcons = c.id, dtc.id
    finally:
        db.close()
    ids = {"pid": pid, "project_id": pid, "cid": cid, "vid": vid, "gid": gid, "gen_id": gid, "generation_id": gid,
           "tcid": tcid,
           "rid": rid, "rule_id": rid, "oracle_rule_id": rid, "ssid": ssid, "aid": aid, "csid": csid,
           "user_id": _user_id("besitzerin")}
    return {"owner": owner, "ids": ids, "constraint": cons, "dt_constraint": dtcons}


def _routes():
    out = []
    for r in app.routes:
        if isinstance(r, APIRoute) and r.path.startswith("/api/"):
            for m in sorted(r.methods - {"HEAD"}):
                out.append((m, r.path))
    return out


def _fill(path, owned):
    def rep(m):
        name = m.group(1)
        if name == "constraint_id":
            return str(owned["dt_constraint"] if "/decision-table/" in path else owned["constraint"])
        if name in ("fmt", "format"):
            return "csv"
        return str(owned["ids"][name])
    return re.sub(r"\{([^}]+)\}", rep, path)


def _project_scoped(path):
    params = set(re.findall(r"\{([^}]+)\}", path))
    return bool(params & set(_PARAMS)) and not path.startswith(("/api/dataclasses", "/api/v1/dataclasses",
                                                                   "/api/datanodes", "/api/v1/datanodes"))


def test_every_api_route_is_classified():
    unclassified = [f"{m} {p}" for m, p in _routes()
                    if not _project_scoped(p) and not p.endswith(BODY_PROJECT_ROUTES) and not GLOBAL_ROUTES.match(p)]
    assert unclassified == [], "Neue Route ohne Projektbezug: in GLOBAL_ROUTES eintragen oder Freigabe pruefen"


def test_non_member_gets_404_on_every_project_route(owned):
    stranger = _make_token_client("fremder_editor", "editor")
    failures = []
    for m, p in _routes():
        if p.endswith(BODY_PROJECT_ROUTES) and m == "POST":
            r = stranger.request(m, p, json={"project_id": owned["ids"]["pid"], "constraint_type": "E", "targets": []})
        elif _project_scoped(p):
            r = stranger.request(m, _fill(p, owned), json={} if m != "GET" else None)
        else:
            continue
        if r.status_code != 404:
            failures.append(f"{m} {p} -> {r.status_code}")
    assert failures == []
    # Projekt ist unveraendert vorhanden
    assert owned["owner"].get(f"/api/projects/{owned['ids']['pid']}/categories").status_code == 200


def test_read_only_member_cannot_change(owned):
    reader = _make_token_client("lese_editor", "editor")
    db = SessionLocal()
    try:
        grant(db, owned["ids"]["pid"], _user_id("lese_editor"), "viewer")
        db.commit()
    finally:
        db.close()
    failures = []
    for m, p in _routes():
        if m == "GET" or not (_project_scoped(p) or p.endswith(BODY_PROJECT_ROUTES)) or p.endswith(READ_ONLY_POSTS):
            continue
        if p.endswith(BODY_PROJECT_ROUTES):
            r = reader.request(m, p, json={"project_id": owned["ids"]["pid"], "constraint_type": "E", "targets": []})
        else:
            r = reader.request(m, _fill(p, owned), json={})
        if r.status_code != 403:
            failures.append(f"{m} {p} -> {r.status_code}")
    assert failures == []
    assert reader.get(f"/api/projects/{owned['ids']['pid']}/info").status_code == 200


def test_project_list_shows_only_shared_projects(owned):
    stranger = _make_token_client("fremder_editor2", "editor")
    assert all(p["id"] != owned["ids"]["pid"] for p in stranger.get("/api/projects").json())
    own = stranger.post("/api/projects", json={"name": "Eigenes Projekt"}).json()["id"]
    assert any(p["id"] == own for p in stranger.get("/api/projects").json())
    admin = _make_token_client("testadmin", "admin")
    ids = {p["id"] for p in admin.get("/api/projects").json()}
    assert {own, owned["ids"]["pid"]} <= ids


def test_sharing_flow(owned):
    owner = owned["owner"]
    pid = owned["ids"]["pid"]
    newbie = _make_token_client("neue_kollegin", "viewer")
    nid = _user_id("neue_kollegin")
    assert any(u["username"] == "neue_kollegin" for u in owner.get("/api/sharing/users").json())
    assert newbie.get("/api/sharing/users").status_code == 403
    assert owner.post(f"/api/sharing/project/{pid}/members", json={"user_id": nid, "role": "viewer"}).status_code == 201
    members = owner.get(f"/api/sharing/project/{pid}/members").json()
    assert {"user_id": nid, "username": "neue_kollegin", "role": "viewer"} in members
    assert newbie.get(f"/api/projects/{pid}/categories").status_code == 200
    assert owner.patch(f"/api/sharing/project/{pid}/members/{nid}", json={"role": "editor"}).status_code == 200
    assert owner.delete(f"/api/sharing/project/{pid}/members/{nid}").status_code == 200
    assert newbie.get(f"/api/projects/{pid}/categories").status_code == 404


def test_new_users_see_example_projects():
    admin = _make_token_client("testadmin", "admin")
    r = admin.post("/api/users/", json={"username": "beispiel_leser", "password": "Start-Kennwort-2026!", "role": "viewer"})
    assert r.status_code == 201
    db = SessionLocal()
    try:
        examples = {p.id for p in db.query(models.Project).filter_by(is_example=True).all()}
        shared = {m.project_id for m in db.query(models.ProjectMembership).filter_by(user_id=r.json()["id"]).all()}
    finally:
        db.close()
    assert examples and examples <= shared


def test_migration_shares_existing_projects_once():
    from app.project_access import MIGRATION_KEY, migrate_existing_projects
    _make_token_client("altnutzer", "editor")
    db = SessionLocal()
    try:
        state = db.get(models.AppState, MIGRATION_KEY)
        if state is not None:
            db.delete(state)
        p = models.Project(name="Altbestand")
        db.add(p)
        db.flush()
        db.query(models.ProjectMembership).filter_by(project_id=p.id).delete()
        db.commit()
        migrate_existing_projects(db)
        uid = db.query(User).filter_by(username="altnutzer").one().id
        m = db.query(models.ProjectMembership).filter_by(project_id=p.id, user_id=uid).one()
        assert m.role == "editor"
        later = models.Project(name="Nach der Migration")
        db.add(later)
        db.flush()
        db.query(models.ProjectMembership).filter_by(project_id=later.id).delete()
        db.commit()
        migrate_existing_projects(db)  # zweiter Lauf aendert nichts
        assert db.query(models.ProjectMembership).filter_by(project_id=later.id).count() == 0
    finally:
        db.close()


# ---------------------------------------------------------------------------
# CSRF und Security-Header
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("headers,expected", [
    ({"Origin": "http://localhost:9999"}, 403),
    ({"Origin": "null"}, 403),
    ({"Referer": "http://evil.example/x"}, 403),
    ({"Origin": "http://testserver"}, 200),
    ({"Origin": "http://localhost:5173"}, 200),  # Entwicklungs-Frontend (CORS-Liste)
    ({}, 200),
])
def test_csrf_origin_check(auth_client, headers, expected):
    r = auth_client.post("/api/projects", json={"name": f"CSRF {headers}"}, headers=headers)
    assert r.status_code == expected
    if expected == 403:
        assert r.json()["code"] == "csrf_origin_mismatch"


def test_csrf_check_also_for_uploads(auth_client):
    pid = auth_client.post("/api/projects", json={"name": "Upload CSRF"}).json()["id"]
    r = auth_client.post(f"/api/projects/{pid}/attachments", files={"file": ("a.txt", b"x", "text/plain")},
                         headers={"Origin": "http://localhost:9999"})
    assert r.status_code == 403


def test_security_headers(auth_client):
    for path in ("/api/projects", "/health"):
        h = auth_client.get(path).headers
        assert h["x-frame-options"] == "DENY"
        assert h["x-content-type-options"] == "nosniff"
        assert h["referrer-policy"] == "same-origin"
        assert "frame-ancestors 'none'" in h["content-security-policy"]
        assert "script-src 'self'" in h["content-security-policy"]


# ---------------------------------------------------------------------------
# Anmeldung
# ---------------------------------------------------------------------------

def _remote_client():
    return TestClient(app, client=("192.168.1.50", 40000))


def test_default_password_only_from_this_computer():
    db = SessionLocal()
    try:
        user = db.query(User).filter_by(username="erststart").first() or User(username="erststart", role="admin")
        user.set_password("changeme123!")
        user.is_active = True
        user.default_password_active = True
        db.add(user)
        db.commit()
    finally:
        db.close()
    remote = _remote_client()
    r = remote.post("/auth/login", data={"username": "erststart", "password": "changeme123!"})
    # aus dem Netz wie ein falsches Passwort (keine Auskunft, ob das Erst-Passwort noch gilt)
    assert r.status_code == 401
    assert remote.get("/auth/first-start-hint").json() == {"show_hint": False}
    local = TestClient(app, client=("127.0.0.1", 40000))
    assert local.post("/auth/login", data={"username": "erststart", "password": "changeme123!"}).status_code == 200


def test_password_spraying_is_limited_per_ip():
    c = _remote_client()
    codes = [c.post("/auth/login", data={"username": f"spray{i}", "password": "Sommer2026!"}).status_code
             for i in range(35)]
    assert codes[:30] == [401] * 30
    assert set(codes[30:]) == {429}


def test_unknown_user_runs_dummy_password_check(monkeypatch):
    import app.routers.auth as auth_router
    calls = []
    monkeypatch.setattr(auth_router, "verify_dummy_password", lambda pw: calls.append(pw))
    TestClient(app).post("/auth/login", data={"username": "gibt_es_nicht", "password": "x-y-z"})
    assert calls == ["x-y-z"]


def test_logout_revokes_access_token():
    c = TestClient(app)
    _make_token_client("abmelder", "editor")
    db = SessionLocal()
    try:
        u = db.query(User).filter_by(username="abmelder").one()
        u.set_password("Abmelde-Kennwort-2026!")
        db.commit()
    finally:
        db.close()
    assert c.post("/auth/login", data={"username": "abmelder", "password": "Abmelde-Kennwort-2026!"}).status_code == 200
    token = c.cookies.get("access_token")
    assert c.post("/auth/logout").status_code == 200
    assert TestClient(app, cookies={"access_token": token}).get("/api/projects").status_code == 401


# ---------------------------------------------------------------------------
# Exporte und Eingabegrenzen
# ---------------------------------------------------------------------------

def test_coverage_csv_escapes_formulas(auth_client):
    pid = auth_client.post("/api/projects", json={"name": "Formeln"}).json()["id"]
    for name, vals in (("K1", ["=HYPERLINK(\"http://x\")", "+1"]), ("K2", ["@SUM(1)", "b"]), ("K3", ["c", "d"])):
        cid = auth_client.post(f"/api/projects/{pid}/categories", json={"name": name}).json()["id"]
        for v in vals:
            auth_client.post(f"/api/categories/{cid}/values", json={"value": v})
    gid = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "each"}).json()["generation_id"]
    text = auth_client.get(f"/api/generations/{gid}/coverage/missing?format=csv").content.decode("utf-8-sig")
    cells = [c.strip('"') for line in text.splitlines()[1:] for c in line.split(";")]
    assert cells and not any(c[:1] in "=+-@" for c in cells)


def test_model_export_with_special_project_names(admin_client):
    for name in ('Mit "Anführung"', "Ümlaut – Strich ✓"):
        pid = admin_client.post("/api/projects", json={"name": name}).json()["id"]
        r = admin_client.get(f"/api/v1/projects/{pid}/model?format=yaml")
        assert r.status_code == 200
        cd = r.headers["content-disposition"]
        assert cd.startswith('attachment; filename="') and "filename*=UTF-8''" in cd
        assert cd.count('"') == 2


def test_duplicate_names_with_umlauts_and_rename(auth_client):
    assert auth_client.post("/api/projects", json={"name": "Überprüfung"}).status_code == 200
    assert auth_client.post("/api/projects", json={"name": "überprüfung"}).status_code == 409
    other = auth_client.post("/api/projects", json={"name": "Anderes Ü"}).json()["id"]
    assert auth_client.put(f"/api/projects/{other}", json={"name": "ÜBERPRÜFUNG"}).status_code == 409
    assert auth_client.put(f"/api/projects/{other}", json={"name": "Anderes Ü neu"}).status_code == 200


def test_restore_rejects_too_large_unpacked_backup(admin_client, monkeypatch):
    import app.config as config
    monkeypatch.setattr(config, "GREAT_MAX_BACKUP_MB", 1)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("backup.json", json.dumps({"version": "2.0", "exported_at": "x", "projects": []}))
        for i in range(25):
            zf.writestr(f"attachments/{i}", b"\0" * (1024 * 1000))
    r = admin_client.post("/api/backup/restore", files={"file": ("b.zip", buf.getvalue(), "application/zip")}, data={"current_password": "testpass123"})
    assert r.status_code == 413


def test_model_import_limit_and_expression_size(admin_client):
    r = admin_client.post("/api/v1/projects/import-model", content=b"#" * (6 * 1024 * 1024),
                          headers={"Content-Type": "text/yaml"})
    assert r.status_code == 413
    anchors = ["    a0: &a0 [x, x, x, x, x, x, x, x, x, x]"]
    for i in range(1, 4):
        anchors.append(f"    a{i}: &a{i} [" + ", ".join([f"*a{i-1}"] * 10) + "]")
    body = "\n".join(["schemaVersion: 1", "projectName: Aufgeblaeht", "categories:", "- name: K", "  values:",
                      "  - value: a", "constraints:", "- name: C", "  kind: forbid", "  expression:", "    op: and",
                      *anchors]) + "\n"
    r = admin_client.post("/api/v1/projects/import-model", content=body.encode(), headers={"Content-Type": "text/yaml"})
    assert r.status_code in (400, 422)
    assert "zu gross" in r.text


def test_requirements_lock_matches_requirements():
    import pathlib
    from packaging.requirements import Requirement
    root = pathlib.Path(__file__).resolve().parents[1]
    pins = {}
    for line in (root / "requirements.lock").read_text(encoding="utf-8").splitlines():
        if "==" in line and not line.startswith("#"):
            name, version = line.split("==")
            pins[re.sub(r"[-_.]+", "-", name).lower()] = version
    for line in (root / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        req = Requirement(line)
        name = re.sub(r"[-_.]+", "-", req.name).lower()
        if req.marker and not req.marker.evaluate():
            continue
        assert name in pins, f"{name} fehlt in requirements.lock"
        assert req.specifier.contains(pins[name], prereleases=True), f"{name}=={pins[name]} passt nicht zu {req}"
