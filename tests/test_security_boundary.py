"""Anmeldung, Sitzungen und Vertrauensgrenze: Herkunft der Anfrage, Host, Proxy, Tokens."""
import json
import os
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient

from app import auth_utils, config
from app.database import SessionLocal
from app.main import app
from app.models.auth import RefreshToken, User
from app.rate_limiter import RateLimiter

ROOT = Path(__file__).resolve().parents[1]
INITIAL = "changeme123!"


def _user(name: str, password: str, role: str = "editor", default: bool = False) -> int:
    db = SessionLocal()
    try:
        u = db.query(User).filter_by(username=name).first() or User(username=name, role=role)
        u.role = role
        u.set_password(password)
        u.is_active = True
        u.default_password_active = default
        db.add(u)
        db.commit()
        return u.id
    finally:
        db.close()


def _login(c: TestClient, name: str, password: str, **kw):
    return c.post("/auth/login", data={"username": name, "password": password}, **kw)


class _Req:
    """Minimale Anfrage fuer die Herkunftspruefung."""

    def __init__(self, peer: str, headers: dict | None = None, scheme: str = "http"):
        self.client = type("C", (), {"host": peer})()
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.url = type("U", (), {"scheme": scheme})()


# ---------------------------------------------------------------------------
# Start: die Anwendung darf nur unter einem Modulnamen geladen werden
# ---------------------------------------------------------------------------

def test_app_cannot_be_loaded_as_src_app():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    r = subprocess.run([sys.executable, "-c", "import src.app.main"], cwd=ROOT, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode != 0
    assert "--app-dir src" in r.stderr


def test_start_scripts_use_single_module_name():
    for name in ("Start.bat", "start-dev.bat", "Start.sh"):
        text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
        assert "src.app.main" not in text, name
        assert "app.main:app" in text and "--app-dir src" in text, name


# ---------------------------------------------------------------------------
# Herkunft der Anfrage (Proxy-Header)
# ---------------------------------------------------------------------------

def test_client_ip_ignores_forwarded_header_without_trust(monkeypatch):
    monkeypatch.setattr(config, "GREAT_TRUST_PROXY_HEADERS", False)
    assert auth_utils.client_ip(_Req("10.1.1.1", {"X-Forwarded-For": "127.0.0.1"})) == "10.1.1.1"


def test_client_ip_uses_rightmost_untrusted_hop(monkeypatch):
    monkeypatch.setattr(config, "GREAT_TRUST_PROXY_HEADERS", True)
    monkeypatch.setattr(config, "GREAT_TRUSTED_PROXIES", ["127.0.0.1", "::1", "10.0.0.0/8"])
    assert auth_utils.client_ip(_Req("127.0.0.1", {"X-Forwarded-For": "127.0.0.1, 8.8.8.8"})) == "8.8.8.8"
    assert auth_utils.client_ip(_Req("127.0.0.1", {"X-Forwarded-For": "1.2.3.4, 8.8.8.8, 10.0.0.7"})) == "8.8.8.8"
    # Anfrage kommt nicht vom Proxy: der Header zaehlt nicht
    assert auth_utils.client_ip(_Req("203.0.113.9", {"X-Forwarded-For": "127.0.0.1"})) == "203.0.113.9"


def test_initial_password_rejected_with_spoofed_forwarded_entry(monkeypatch):
    monkeypatch.setattr(config, "GREAT_TRUST_PROXY_HEADERS", True)
    _user("erst_proxy", INITIAL, role="admin", default=True)
    c = TestClient(app, client=("127.0.0.1", 40000))
    r = _login(c, "erst_proxy", INITIAL, headers={"X-Forwarded-For": "127.0.0.1, 8.8.8.8"})
    assert r.status_code == 401


def test_initial_password_rejected_through_local_proxy_without_trust(monkeypatch):
    monkeypatch.setattr(config, "GREAT_TRUST_PROXY_HEADERS", False)
    _user("erst_lokalproxy", INITIAL, role="admin", default=True)
    c = TestClient(app, client=("127.0.0.1", 40000))
    assert _login(c, "erst_lokalproxy", INITIAL, headers={"X-Forwarded-For": "8.8.8.8"}).status_code == 401
    assert _login(c, "erst_lokalproxy", INITIAL).status_code == 200


def test_legacy_initial_password_also_only_local():
    _user("erst_alt", "admin123", role="admin", default=True)
    remote = TestClient(app, client=("192.168.1.51", 40000))
    assert _login(remote, "erst_alt", "admin123").status_code == 401


def test_remote_initial_password_answer_equals_wrong_password():
    _user("erst_orakel", INITIAL, role="admin", default=True)
    remote = TestClient(app, client=("192.168.1.52", 40000))
    right = _login(remote, "erst_orakel", INITIAL)
    wrong = _login(remote, "erst_orakel", "ganz-falsch-123")
    assert right.status_code == wrong.status_code == 401
    assert right.json()["detail"] == wrong.json()["detail"]


# ---------------------------------------------------------------------------
# Rate-Limits beim Anmelden
# ---------------------------------------------------------------------------

def test_ip_limit_does_not_block_correct_credentials():
    _user("legitim", "Legitim-Kennwort-2026!")
    c = TestClient(app, client=("192.168.1.60", 40000))
    for i in range(35):
        _login(c, f"unbekannt{i}", "falsch-falsch")
    assert _login(c, "legitim", "Legitim-Kennwort-2026!").status_code == 200
    assert _login(c, "legitim", "falsch-falsch").status_code == 429


def test_account_limit_applies_across_addresses(monkeypatch):
    monkeypatch.setattr(config, "GREAT_TRUST_PROXY_HEADERS", True)
    _user("zielkonto", "Ziel-Kennwort-2026!")
    c = TestClient(app, client=("127.0.0.1", 40000))
    codes = [_login(c, "zielkonto", f"rate-{i}", headers={"X-Forwarded-For": f"10.9.0.{i}"}).status_code
             for i in range(config.GREAT_LOGIN_ACCOUNT_MAX_FAILURES + 3)]
    assert codes[:config.GREAT_LOGIN_ACCOUNT_MAX_FAILURES] == [401] * config.GREAT_LOGIN_ACCOUNT_MAX_FAILURES
    assert set(codes[config.GREAT_LOGIN_ACCOUNT_MAX_FAILURES:]) == {429}


def test_rate_limiter_counts_correctly_under_threads():
    rl = RateLimiter(max_attempts=100_000, time_window=60)

    def hit():
        for _ in range(500):
            rl.is_rate_limited("k", is_failure=True)

    threads = [threading.Thread(target=hit) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(rl._requests["k"]) == 4000


# ---------------------------------------------------------------------------
# Host und CSRF
# ---------------------------------------------------------------------------

def test_unknown_host_is_rejected():
    r = TestClient(app, base_url="http://evil.example:8000").get("/health")
    assert r.status_code == 400
    assert r.json()["code"] == "invalid_host"


def test_local_hosts_are_allowed():
    for base in ("http://localhost:8000", "http://127.0.0.1:8000", "http://[::1]:8000"):
        assert TestClient(app, base_url=base).get("/health").status_code == 200, base


def test_default_allowed_hosts():
    local = config.default_allowed_hosts("127.0.0.1")
    assert {"localhost", "127.0.0.1", "::1"} <= set(local)
    assert "*" not in local
    lan = config.default_allowed_hosts("0.0.0.0")
    assert {"localhost", "127.0.0.1"} <= set(lan)
    assert "*" not in lan


def test_csrf_check_kept_when_cookie_and_bearer_are_sent(auth_client):
    r = auth_client.post("/api/projects", json={"name": "csrf-bearer"},
                         headers={"Origin": "http://evil.example", "Authorization": "Bearer quatsch"})
    assert r.status_code == 403


# ---------------------------------------------------------------------------
# Statusabfrage und API-Dokumentation
# ---------------------------------------------------------------------------

def test_health_without_login_only_reports_status(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_health_details_for_admin(admin_client):
    body = admin_client.get("/health").json()
    assert body["status"] == "ok" and "version" in body and body["db"] == "ok"


def test_health_hides_database_error_text(admin_client, monkeypatch):
    from app.routers import api_health

    def boom(*a, **k):
        raise RuntimeError("geheimer-pfad C:/daten/great.db")
    monkeypatch.setattr(api_health, "_ping", boom)
    body = admin_client.get("/health").json()
    assert body["db"] == "error"
    assert "geheimer" not in json.dumps(body)


def test_docs_refusal_has_security_headers(client):
    r = client.get("/openapi.json", follow_redirects=False)
    assert r.status_code in (302, 401, 403)
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"


def test_docs_blocked_while_password_change_pending(admin_client):
    db = SessionLocal()
    try:
        u = db.query(User).filter_by(username="testadmin").one()
        u.default_password_active = True
        db.commit()
    finally:
        db.close()
    assert admin_client.get("/openapi.json", follow_redirects=False).status_code in (302, 403)


# ---------------------------------------------------------------------------
# Passwortwechsel
# ---------------------------------------------------------------------------

def test_change_to_initial_password_reports_is_default():
    _user("wechsler", "Wechsel-Kennwort-2026!")
    c = TestClient(app)
    assert _login(c, "wechsler", "Wechsel-Kennwort-2026!").status_code == 200
    r = c.post("/auth/change-password", json={"current_password": "Wechsel-Kennwort-2026!", "new_password": INITIAL})
    assert r.status_code == 400
    assert "password_is_default" in json.dumps(r.json())


# ---------------------------------------------------------------------------
# Tokens und Sitzungen
# ---------------------------------------------------------------------------

def test_refresh_token_stored_hashed_and_reuse_revokes_family():
    uid = _user("rotierer", "Rotier-Kennwort-2026!")
    c = TestClient(app)
    assert _login(c, "rotierer", "Rotier-Kennwort-2026!").status_code == 200
    first = c.cookies.get("refresh_token")
    db = SessionLocal()
    try:
        stored = [rt.token for rt in db.query(RefreshToken).filter_by(user_id=uid).all()]
    finally:
        db.close()
    assert stored and first not in stored
    assert c.post("/auth/refresh").status_code == 200
    second = c.cookies.get("refresh_token")
    assert second and second != first
    # alter, bereits rotierter Token wird erneut verwendet
    assert TestClient(app, cookies={"refresh_token": first}).post("/auth/refresh").status_code == 401
    # danach gilt auch der neue nicht mehr
    assert TestClient(app, cookies={"refresh_token": second}).post("/auth/refresh").status_code == 401


def test_expired_refresh_tokens_are_cleaned_up():
    uid = _user("aufraeumer", "Aufraeum-Kennwort-2026!")
    db = SessionLocal()
    try:
        db.add(RefreshToken(user_id=uid, token="alt", expires_at=datetime.now(timezone.utc) - timedelta(days=1)))
        db.commit()
    finally:
        db.close()
    assert _login(TestClient(app), "aufraeumer", "Aufraeum-Kennwort-2026!").status_code == 200
    db = SessionLocal()
    try:
        assert db.query(RefreshToken).filter_by(user_id=uid, token="alt").count() == 0
    finally:
        db.close()


def test_logout_revocation_survives_restart():
    _user("abmelder2", "Abmelde-Kennwort-2026!")
    c = TestClient(app)
    assert _login(c, "abmelder2", "Abmelde-Kennwort-2026!").status_code == 200
    token = c.cookies.get("access_token")
    assert c.post("/auth/logout").status_code == 200
    auth_utils._REVOKED_JTI.clear()  # wie nach einem Neustart
    assert TestClient(app, cookies={"access_token": token}).get("/api/projects").status_code == 401


def test_access_check_requires_access_token_type():
    uid = _user("typpruefer", "Typ-Kennwort-2026!")
    forged = jwt.encode({"sub": str(uid), "type": "refresh", "tv": 0, "jti": "x",
                         "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
                        config.JWT_SECRET_KEY, algorithm="HS256")
    assert TestClient(app, cookies={"access_token": forged}).get("/api/projects").status_code == 401


def test_jwt_algorithm_is_fixed():
    assert config.JWT_ALGORITHM == "HS256"
    assert not hasattr(auth_utils, "decode_token")


def test_secret_file_written_safely_and_defect_logged(tmp_path, caplog):
    path = tmp_path / "jwt_secrets.json"
    a, r = config._load_or_create_jwt_secrets(path)
    assert a and r and json.loads(path.read_text(encoding="utf-8")) == {"access": a, "refresh": r}
    if os.name != "nt":
        assert (path.stat().st_mode & 0o777) == 0o600
    assert config._load_or_create_jwt_secrets(path) == (a, r)
    path.write_text("kaputt", encoding="utf-8")
    with caplog.at_level("WARNING"):
        a2, _ = config._load_or_create_jwt_secrets(path)
    assert a2 != a
    assert any("jwt_secrets" in rec.getMessage() for rec in caplog.records)


def test_cookies_secure_and_hsts_over_https():
    _user("https_nutzer", "Https-Kennwort-2026!")
    c = TestClient(app, base_url="https://localhost")
    r = _login(c, "https_nutzer", "Https-Kennwort-2026!")
    assert r.status_code == 200
    assert all("secure" in v.lower() for v in r.headers.get_list("set-cookie"))
    assert "max-age" in r.headers.get("strict-transport-security", "")


def test_no_secure_flag_and_hsts_over_plain_http():
    _user("http_nutzer", "Http-Kennwort-2026!")
    r = _login(TestClient(app, base_url="http://localhost"), "http_nutzer", "Http-Kennwort-2026!")
    assert r.status_code == 200
    assert not any("secure" in v.lower() for v in r.headers.get_list("set-cookie"))
    assert "strict-transport-security" not in r.headers


@pytest.mark.parametrize("proto,expected", [("https", True), ("http", False)])
def test_https_behind_trusted_proxy(monkeypatch, proto, expected):
    monkeypatch.setattr(config, "GREAT_TRUST_PROXY_HEADERS", True)
    assert auth_utils.request_is_https(_Req("127.0.0.1", {"X-Forwarded-Proto": proto})) is expected
    assert auth_utils.request_is_https(_Req("203.0.113.9", {"X-Forwarded-Proto": "https"})) is False


# --- Nachtrag Code-Review: IP-Ermittlung beim API-Token und Passwortliste ---

def test_api_token_failures_behind_proxy_count_per_client(monkeypatch):
    """Hinter einem vertrauten Proxy zaehlen Token-Fehlversuche je Client, nicht fuer alle Nutzer des Proxys."""
    from fastapi.testclient import TestClient
    from app import config
    from app.main import app

    monkeypatch.setattr(config, "GREAT_TRUST_PROXY_HEADERS", True)
    monkeypatch.setattr(config, "GREAT_TRUSTED_PROXIES", ["127.0.0.1"])
    proxy = TestClient(app, client=("127.0.0.1", 50000))
    for _ in range(25):
        proxy.get("/api/projects", headers={"Authorization": "Bearer great_ungueltig",
                                            "X-Forwarded-For": "203.0.113.7"})
    r = proxy.get("/api/projects", headers={"Authorization": "Bearer great_ungueltig",
                                            "X-Forwarded-For": "198.51.100.9"})
    assert r.status_code != 429, "Fehlversuche eines Clients sperren alle anderen hinter dem Proxy"


def test_common_password_list_never_published_empty(monkeypatch):
    """Die Liste haeufiger Passwoerter wird erst veroeffentlicht, wenn sie vollstaendig geladen ist."""
    from app import password_policy

    seen = []
    real_read = password_policy.pathlib.Path.read_text

    def spy(self, *a, **kw):
        seen.append(password_policy._COMMON_PASSWORDS)  # Zustand waehrend des Ladens
        return real_read(self, *a, **kw)

    monkeypatch.setattr(password_policy, "_COMMON_PASSWORDS", None)
    monkeypatch.setattr(password_policy.pathlib.Path, "read_text", spy)
    loaded = password_policy._load_common_passwords()
    assert loaded, "Liste leer"
    assert seen and seen[0] is None, "waehrend des Ladens war bereits eine (leere) Liste sichtbar"
