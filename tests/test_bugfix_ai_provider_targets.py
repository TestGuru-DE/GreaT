"""KI-Anbieter: Ziel-URLs im internen Netz nur fuer lokale Modelle bzw. mit Freigabe per
Umgebungsvariable; gespeicherter Key geht nicht ungefragt an eine geaenderte URL."""
import httpx
import pytest

from app.ai import providers as prov
from app.database import SessionLocal
from app.models.ai import AiProvider, AiProviderUser


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv("GREAT_AI_ALLOW_PRIVATE_URLS", raising=False)

    def purge():
        db = SessionLocal()
        try:
            db.query(AiProviderUser).delete()
            db.query(AiProvider).delete()
            db.commit()
        finally:
            db.close()
    purge()
    yield
    prov.set_transport(None)
    purge()


def _cfg(kind, url):
    return prov.ProviderConfig(kind=kind, model="m", api_key="k", base_url=url)


@pytest.mark.parametrize("url", ["http://localhost:11434/v1", "http://127.0.0.1:1234/v1", "http://[::1]:8080/v1"])
def test_local_model_on_loopback_allowed(url):
    prov.validate_config(_cfg("openai_compatible", url))


@pytest.mark.parametrize("kind,url", [
    ("openai_compatible", "http://169.254.169.254/latest/meta-data/"),
    ("openai_compatible", "http://10.0.0.5:11434/v1"),
    ("openai_compatible", "http://192.168.1.20/v1"),
    ("openai_compatible", "http://metadata.google.internal/v1"),
    ("openai", "http://127.0.0.1:8080/internal"),
    ("azure_openai", "https://localhost/x"),
])
def test_internal_targets_rejected(kind, url):
    with pytest.raises(prov.AiError) as err:
        prov.validate_config(_cfg(kind, url))
    assert err.value.code == "config_invalid"


def test_env_allows_private_targets(monkeypatch):
    monkeypatch.setenv("GREAT_AI_ALLOW_PRIVATE_URLS", "1")
    prov.validate_config(_cfg("openai_compatible", "http://10.0.0.5:11434/v1"))
    prov.validate_config(_cfg("openai", "http://127.0.0.1:8080/v1"))


def test_hostname_resolving_to_internal_address_rejected(monkeypatch):
    monkeypatch.setattr(prov, "_resolve", lambda host: ["169.254.169.254"])
    with pytest.raises(prov.AiError):
        prov.validate_config(_cfg("openai_compatible", "http://harmlos.example/v1"))


def test_api_rejects_metadata_url(admin_client):
    r = admin_client.post("/api/ai/providers", json={
        "name": "X", "kind": "openai_compatible", "model": "m", "base_url": "http://169.254.169.254/latest/"})
    assert r.status_code == 422


def test_changing_url_requires_key_again(admin_client):
    r = admin_client.post("/api/ai/providers", json={
        "name": "Lokal", "kind": "openai_compatible", "model": "m", "base_url": "http://localhost:11434/v1",
        "api_key": "sk-geheim-123456"})
    assert r.status_code in (200, 201), r.text
    pid = r.json()["id"]
    base = {"name": "Lokal", "kind": "openai_compatible", "model": "m"}
    r = admin_client.put(f"/api/ai/providers/{pid}", json={**base, "base_url": "http://127.0.0.1:9999/v1"})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "ai_key_required"
    # gleiche URL ohne Key: Key bleibt erhalten
    r = admin_client.put(f"/api/ai/providers/{pid}", json={**base, "base_url": "http://localhost:11434/v1"})
    assert r.status_code == 200 and r.json()["has_key"] is True
    # neue URL mit neuem Key
    r = admin_client.put(f"/api/ai/providers/{pid}", json={**base, "base_url": "http://127.0.0.1:9999/v1",
                                                           "api_key": "sk-neu-1234567"})
    assert r.status_code == 200


def test_model_is_url_encoded_in_path():
    seen = []
    prov.set_transport(httpx.MockTransport(lambda req: (seen.append(str(req.url)), httpx.Response(
        200, json={"candidates": [{"content": {"parts": [{"text": "OK"}]}}]}))[1]))
    prov.complete(prov.ProviderConfig("gemini", "x/../../evil?y=1", api_key="k"), [prov.Message("user", "hi")])
    assert "/models/x%2F..%2F..%2Fevil%3Fy%3D1:generateContent" in seen[0]
