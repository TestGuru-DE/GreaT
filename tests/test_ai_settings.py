"""KI-Anbindung in den Einstellungen: Anbieter, verschluesselte Keys, Freigaben, Limits, Protokoll.

Es wird keine echte KI angesprochen: Der HTTP-Transport der Anbieter-Schicht ist ersetzt.
"""
import json

import httpx
import pytest

from app import secret_store
from app.ai import providers as prov
from app.ai import service
from app.database import SessionLocal
from app.models import AppState
from app.models.ai import AiCallLog, AiProvider, AiProviderUser
from app.models.auth import User

SECRET = "sk-test-1234567890abcdWXYZ"


@pytest.fixture(autouse=True)
def _clean_ai():
    def purge():
        db = SessionLocal()
        try:
            db.query(AiCallLog).delete()
            db.query(AiProviderUser).delete()
            db.query(AiProvider).delete()
            db.query(AppState).filter(AppState.key.like("ai_limit_%")).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()
    purge()
    yield
    prov.set_transport(None)
    purge()


class FakeAi:
    """Simulierter Anbieter: merkt sich die Anfragen, antwortet je nach URL im passenden Format."""

    def __init__(self, status=200):
        self.status = status
        self.requests: list[httpx.Request] = []
        prov.set_transport(httpx.MockTransport(self.handle))

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status, json={"error": "x"})
        url = str(request.url)
        if "anthropic" in url:
            return httpx.Response(200, json={"content": [{"type": "text", "text": "OK"}],
                                             "usage": {"input_tokens": 7, "output_tokens": 2}})
        if "generativelanguage" in url:
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "OK"}]}}],
                                             "usageMetadata": {"promptTokenCount": 6, "candidatesTokenCount": 1}})
        return httpx.Response(200, json={"choices": [{"message": {"content": "OK"}}],
                                         "usage": {"prompt_tokens": 5, "completion_tokens": 1}})


def _provider(**over):
    data = {"name": "GPT", "kind": "openai", "model": "gpt-4o-mini", "api_key": SECRET,
            "approved": True, "available_to_all": True}
    data.update(over)
    return data


def _user_id(username):
    db = SessionLocal()
    try:
        return db.query(User).filter(User.username == username).one().id
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Verschluesselung und Anlegen
# ---------------------------------------------------------------------------

def test_secret_store_roundtrip():
    token = secret_store.encrypt(SECRET)
    assert SECRET not in token
    assert secret_store.decrypt(token) == SECRET
    assert secret_store.hint(SECRET) == "…WXYZ"
    assert secret_store.hint("kurz") == "…"


def test_create_provider_stores_key_encrypted_and_never_returns_it(admin_client):
    r = admin_client.post("/api/ai/providers", json=_provider())
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["has_key"] is True and body["key_hint"] == "…WXYZ" and body["cloud"] is True
    assert SECRET not in json.dumps(body)
    assert SECRET not in admin_client.get("/api/ai/providers").text
    db = SessionLocal()
    try:
        stored = db.query(AiProvider).one()
        assert SECRET not in (stored.api_key_enc or "")
        assert secret_store.decrypt(stored.api_key_enc) == SECRET
    finally:
        db.close()


def test_update_keeps_key_when_empty_and_can_clear_it(admin_client):
    pid = admin_client.post("/api/ai/providers", json=_provider()).json()["id"]
    r = admin_client.put(f"/api/ai/providers/{pid}", json=_provider(model="gpt-4o", api_key=""))
    assert r.json()["has_key"] is True and r.json()["model"] == "gpt-4o"
    r = admin_client.put(f"/api/ai/providers/{pid}",
                         json=_provider(kind="openai_compatible", base_url="http://localhost:11434/v1",
                                        api_key="", clear_key=True))
    assert r.status_code == 200, r.text
    assert r.json()["has_key"] is False and r.json()["cloud"] is False


@pytest.mark.parametrize("payload,fragment", [
    (_provider(api_key=None), "API-Key"),
    (_provider(kind="azure_openai"), "URL"),
    (_provider(kind="openai_compatible", base_url="ftp://x"), "http"),
])
def test_required_fields_per_kind(admin_client, payload, fragment):
    r = admin_client.post("/api/ai/providers", json=payload)
    assert r.status_code == 422, r.text
    assert fragment in r.json()["detail"]["detail"]


def test_unknown_kind_and_duplicate_name(admin_client):
    assert admin_client.post("/api/ai/providers", json=_provider(kind="skynet")).status_code == 422
    assert admin_client.post("/api/ai/providers", json=_provider()).status_code == 201
    assert admin_client.post("/api/ai/providers", json=_provider()).status_code == 409


def test_local_provider_without_key(admin_client):
    r = admin_client.post("/api/ai/providers", json=_provider(
        name="Ollama", kind="openai_compatible", base_url="http://localhost:11434/v1", api_key=None))
    assert r.status_code == 201, r.text


# ---------------------------------------------------------------------------
# Rechte
# ---------------------------------------------------------------------------

def test_only_admin_manages_providers(auth_client, admin_client):
    assert auth_client.get("/api/ai/providers").status_code == 403
    assert auth_client.post("/api/ai/providers", json=_provider()).status_code == 403
    assert auth_client.get("/api/ai/settings").status_code == 403
    assert auth_client.get("/api/ai/log").status_code == 403


def test_available_respects_approval_and_assignment(admin_client, auth_client):
    editor_id = _user_id("testuser")
    admin_client.post("/api/ai/providers", json=_provider(name="Offen"))
    admin_client.post("/api/ai/providers", json=_provider(name="Nicht freigegeben", approved=False))
    admin_client.post("/api/ai/providers", json=_provider(name="Nur andere", available_to_all=False))
    admin_client.post("/api/ai/providers", json=_provider(name="Zugewiesen", available_to_all=False,
                                                         user_ids=[editor_id, 999999]))
    names = [p["name"] for p in auth_client.get("/api/ai/available").json()]
    assert names == ["Offen", "Zugewiesen"]
    zugewiesen = next(p for p in admin_client.get("/api/ai/providers").json() if p["name"] == "Zugewiesen")
    assert zugewiesen["user_ids"] == [editor_id]  # unbekannte Benutzer werden ignoriert
    assert "key_hint" not in auth_client.get("/api/ai/available").json()[0]


def test_api_token_cannot_use_ai_endpoints():
    from app.auth_deps import _is_api_token_blocked_path
    assert _is_api_token_blocked_path("/api/ai/providers")
    assert _is_api_token_blocked_path("/api/v1/ai/available")


# ---------------------------------------------------------------------------
# Verbindungstest und Anbieter-Formate
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("kind,extra,url_part,auth_header", [
    ("openai", {}, "api.openai.com/v1/chat/completions", "authorization"),
    ("mistral", {}, "api.mistral.ai/v1/chat/completions", "authorization"),
    ("anthropic", {}, "api.anthropic.com/v1/messages", "x-api-key"),
    ("gemini", {}, "models/gpt-4o-mini:generateContent", "x-goog-api-key"),
    ("azure_openai", {"base_url": "https://firma.openai.azure.com"},
     "openai/deployments/gpt-4o-mini/chat/completions?api-version=", "api-key"),
])
def test_connection_test_per_kind(admin_client, kind, extra, url_part, auth_header):
    fake = FakeAi()
    pid = admin_client.post("/api/ai/providers", json=_provider(kind=kind, **extra)).json()["id"]
    r = admin_client.post(f"/api/ai/providers/{pid}/test")
    assert r.status_code == 200 and r.json()["ok"] is True, r.text
    assert r.json()["reply"] == "OK" and r.json()["input_tokens"] > 0
    req = fake.requests[0]
    assert url_part in str(req.url)
    assert SECRET in req.headers[auth_header]
    assert SECRET not in str(req.url)


@pytest.mark.parametrize("status,code", [(401, "auth_failed"), (404, "not_found"), (429, "rate_limited"),
                                         (500, "provider_error")])
def test_connection_test_reports_error_codes_and_logs(admin_client, status, code):
    FakeAi(status=status)
    pid = admin_client.post("/api/ai/providers", json=_provider()).json()["id"]
    r = admin_client.post(f"/api/ai/providers/{pid}/test")
    assert r.json() == {"ok": False, "code": code}
    log = admin_client.get("/api/ai/log").json()
    assert log[0]["success"] is False and log[0]["error_code"] == code and log[0]["purpose"] == "connection_test"


def test_unreachable_provider():
    def boom(request):
        raise httpx.ConnectError("nope")
    prov.set_transport(httpx.MockTransport(boom))
    with pytest.raises(prov.AiError) as err:
        prov.complete(prov.ProviderConfig("openai_compatible", "llama3", base_url="http://localhost:1/v1"),
                      [prov.Message("user", "hi")])
    assert err.value.code == "unreachable"


def test_log_contains_no_content(admin_client):
    FakeAi()
    pid = admin_client.post("/api/ai/providers", json=_provider()).json()["id"]
    admin_client.post(f"/api/ai/providers/{pid}/test")
    entry = admin_client.get("/api/ai/log").json()[0]
    assert entry["username"] == "testadmin" and entry["input_tokens"] == 5 and entry["output_tokens"] == 1
    assert "Reply with OK" not in json.dumps(entry) and SECRET not in json.dumps(entry)


# ---------------------------------------------------------------------------
# Dienst: Freigabe und Kostenlimits
# ---------------------------------------------------------------------------

def _service_setup(admin_client, **over):
    pid = admin_client.post("/api/ai/providers", json=_provider(**over)).json()["id"]
    db = SessionLocal()
    return db, db.get(AiProvider, pid), db.query(User).filter(User.username == "testadmin").one()


def test_call_requires_approval(admin_client):
    FakeAi()
    db, p, admin = _service_setup(admin_client, approved=False)
    try:
        with pytest.raises(service.AiAccessError) as err:
            service.call(db, admin, p, [prov.Message("user", "Anforderung")])
        assert err.value.code == "provider_not_approved"
    finally:
        db.close()


def test_call_denied_for_unassigned_user(admin_client, auth_client):
    FakeAi()
    db, p, _ = _service_setup(admin_client, available_to_all=False)
    try:
        editor = db.query(User).filter(User.username == "testuser").one()
        with pytest.raises(service.AiAccessError) as err:
            service.call(db, editor, p, [prov.Message("user", "x")])
        assert err.value.code == "provider_not_allowed"
    finally:
        db.close()


def test_limits_per_month_and_per_analysis(admin_client):
    FakeAi()
    r = admin_client.put("/api/ai/settings", json={"per_analysis": 100, "per_month": 10})
    assert r.json()["limits"] == {"per_analysis": 100, "per_month": 10}
    db, p, admin = _service_setup(admin_client)
    try:
        with pytest.raises(service.AiAccessError) as err:
            service.call(db, admin, p, [prov.Message("user", "x")], analysis_tokens_used=100)
        assert err.value.code == "analysis_limit_reached"
        service.call(db, admin, p, [prov.Message("user", "x")])   # 6 Tokens
        service.call(db, admin, p, [prov.Message("user", "x")])   # 12 >= 10
        with pytest.raises(service.AiAccessError) as err:
            service.call(db, admin, p, [prov.Message("user", "x")])
        assert err.value.code == "monthly_limit_reached"
    finally:
        db.close()
    usage = admin_client.get("/api/ai/settings").json()["month_usage"]
    assert usage == {"input_tokens": 10, "output_tokens": 2, "total_tokens": 12, "calls": 2}


def test_limits_validation(admin_client):
    assert admin_client.put("/api/ai/settings", json={"per_analysis": -1, "per_month": 0}).status_code == 422


def test_delete_provider(admin_client):
    pid = admin_client.post("/api/ai/providers", json=_provider(available_to_all=False,
                                                                user_ids=[_user_id("testadmin")])).json()["id"]
    assert admin_client.delete(f"/api/ai/providers/{pid}").status_code == 204
    assert admin_client.get("/api/ai/providers").json() == []
    assert admin_client.delete(f"/api/ai/providers/{pid}").status_code == 404


def test_unreadable_key_is_reported(admin_client):
    FakeAi()
    db, p, admin = _service_setup(admin_client)
    try:
        p.api_key_enc = "kaputt"
        db.commit()
        with pytest.raises(service.AiAccessError) as err:
            service.call(db, admin, p, [prov.Message("user", "x")])
        assert err.value.code == "key_unreadable"
    finally:
        db.close()


def test_secret_key_file_is_not_committed_and_survives_updates():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert "great_secret.key" in (root / ".gitignore").read_text(encoding="utf-8").splitlines()
    import importlib.util
    spec = importlib.util.spec_from_file_location("apply_update", root / "tools" / "apply_update.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.is_protected("great_secret.key")
