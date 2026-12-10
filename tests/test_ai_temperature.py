"""Temperatur je KI-Anbieter: Standard 0,2, leer = Anbieterstandard, geht in jeden Aufruf und den Fingerabdruck ein.

Es wird keine echte KI angesprochen (MockTransport).
"""
import json

import httpx

from app.ai import providers as prov
from app.ai.providers import Message, ProviderConfig

from test_ai_chain import ScriptedAi
from test_ai_runs import FINAL, _analysis, _clean, _provider, _start, inline  # noqa: F401


def _body(cfg: ProviderConfig) -> dict:
    seen = {}

    def handle(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        if cfg.kind == "anthropic":
            return httpx.Response(200, json={"content": [{"type": "text", "text": "OK"}], "usage": {}})
        if cfg.kind == "gemini":
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "OK"}]}}]})
        return httpx.Response(200, json={"choices": [{"message": {"content": "OK"}}]})
    prov.set_transport(httpx.MockTransport(handle))
    try:
        prov.complete(cfg, [Message("user", "Hallo")])
    finally:
        prov.set_transport(None)
    return seen


def test_temperature_is_sent_in_each_provider_format():
    for kind in ("openai", "mistral", "azure_openai", "openai_compatible"):
        cfg = ProviderConfig(kind=kind, model="m", api_key="k", base_url="https://x.example", temperature=0.2)
        assert _body(cfg)["temperature"] == 0.2, kind
    assert _body(ProviderConfig(kind="anthropic", model="m", api_key="k", temperature=0.7))["temperature"] == 0.7
    assert _body(ProviderConfig(kind="gemini", model="m", api_key="k", temperature=0))["generationConfig"]["temperature"] == 0


def test_empty_temperature_sends_nothing():
    assert "temperature" not in _body(ProviderConfig(kind="openai", model="m", api_key="k"))
    assert "temperature" not in _body(ProviderConfig(kind="anthropic", model="m", api_key="k"))
    assert "temperature" not in _body(ProviderConfig(kind="gemini", model="m", api_key="k"))["generationConfig"]


def test_provider_default_change_and_limits(admin_client):
    pid = _provider(admin_client)
    p = next(x for x in admin_client.get("/api/ai/providers").json() if x["id"] == pid)
    assert p["temperature"] == 0.2                                      # Standard
    base = {k: p[k] for k in ("name", "kind", "model", "base_url", "approved", "available_to_all")}
    r = admin_client.put(f"/api/ai/providers/{pid}", json={**base, "temperature": None})
    assert r.status_code == 200 and r.json()["temperature"] is None     # leer = Anbieterstandard
    r = admin_client.put(f"/api/ai/providers/{pid}", json={**base, "temperature": 0.756})
    assert r.json()["temperature"] == 0.76
    assert admin_client.put(f"/api/ai/providers/{pid}", json={**base, "temperature": 2.5}).status_code == 422
    assert admin_client.put(f"/api/ai/providers/{pid}", json={**base, "temperature": -0.1}).status_code == 422
    # Anthropic erlaubt hoechstens 1
    r = admin_client.post("/api/ai/providers", json={"name": "Claude", "kind": "anthropic", "model": "claude-x",
                                                      "api_key": "sk-ant-1234567890", "temperature": 1.5})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "ai_config_invalid"


def test_run_uses_temperature_and_fingerprint_follows_it(admin_client, editor_client, inline):  # noqa: F811
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)
    ai = ScriptedAi(["ENTWURF", "KRITIK", json.dumps(FINAL, ensure_ascii=False)])
    run_id = _start(editor_client, aid, rid, pid).json()["id"]
    assert ai.bodies and all(b["temperature"] == 0.2 for b in ai.bodies)
    url = f"/api/ai/analyses/{aid}/runs/{run_id}"
    assert editor_client.get(url).json()["chain_changed"] is False
    # Temperatur aendern: der Lauf ist mit der heutigen Einstellung nicht mehr gleich wiederholbar
    p = next(x for x in admin_client.get("/api/ai/providers").json() if x["id"] == pid)
    base = {k: p[k] for k in ("name", "kind", "model", "base_url", "approved", "available_to_all")}
    assert admin_client.put(f"/api/ai/providers/{pid}", json={**base, "temperature": 0.9}).status_code == 200
    assert editor_client.get(url).json()["chain_changed"] is True
    assert admin_client.put(f"/api/ai/providers/{pid}", json={**base, "temperature": 0.2}).status_code == 200
    assert editor_client.get(url).json()["chain_changed"] is False
