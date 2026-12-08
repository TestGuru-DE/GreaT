"""Agenten-Kette: Standard-Kette, Regeln, Platzhalter, Speichern und Probelauf.

Es wird keine echte KI angesprochen: Der HTTP-Transport der Anbieter-Schicht ist ersetzt.
"""
import json

import httpx
import pytest

from app.ai import chain as ai_chain
from app.ai import prompts
from app.ai import providers as prov
from app.database import SessionLocal
from app.models import AppState, DataNode, DataNodeValue
from app.models.ai import AiAgentStep, AiCallLog, AiProvider, AiProviderUser

FINAL = {"categories": [{"name": "Gewicht", "source": "bis 20 kg",
                         "values": [{"value": "0 kg", "kind": "boundary", "source": "bis 20 kg"}]}],
         "questions": ["Gilt das Limit auch fuer Express?"]}


@pytest.fixture(autouse=True)
def _clean():
    def purge():
        db = SessionLocal()
        try:
            db.query(AiAgentStep).delete()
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


class ScriptedAi:
    """Antwortet je Aufruf mit dem naechsten Text aus ``replies`` (OpenAI-Format) und merkt sich die Prompts."""

    def __init__(self, replies, tokens=(10, 5), fail_at=None):
        self.replies = list(replies)
        self.tokens = tokens
        self.fail_at = fail_at
        self.prompts: list[str] = []
        self.bodies: list[dict] = []
        prov.set_transport(httpx.MockTransport(self.handle))

    def handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        self.bodies.append(body)
        self.prompts.append(body["messages"][-1]["content"])
        if self.fail_at is not None and len(self.prompts) - 1 == self.fail_at:
            return httpx.Response(401, json={"error": "x"})
        text = self.replies[min(len(self.prompts) - 1, len(self.replies) - 1)]
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}],
                                         "usage": {"prompt_tokens": self.tokens[0],
                                                   "completion_tokens": self.tokens[1]}})


def _make_provider(client, **over):
    data = {"name": "GPT", "kind": "openai", "model": "gpt-4o-mini", "api_key": "sk-test-1234567890abcd",
            "approved": True, "available_to_all": True}
    data.update(over)
    r = client.post("/api/ai/providers", json=data)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _default_steps(client):
    return client.get("/api/ai/chain").json()["steps"]


# ---------------------------------------------------------------------------
# Standard-Kette und Regeln
# ---------------------------------------------------------------------------

def test_default_chain_is_analyst_critic_merger_with_datenklassen(admin_client):
    r = admin_client.get("/api/ai/chain")
    assert r.status_code == 200
    data = r.json()
    assert data["is_default"] is True
    assert [s["role"] for s in data["steps"]] == ["analyst", "critic", "merger"]
    assert "datenklassen" in data["placeholders"]
    assert "bugmagnet_werte" not in json.dumps(data)
    analyst = data["steps"][0]
    for lang in ("de", "en"):
        assert "{anforderung}" in analyst[f"prompt_{lang}"]
        assert "{datenklassen}" in analyst[f"prompt_{lang}"]
    assert "{entwurf}" in data["steps"][1]["prompt_de"]
    assert "{kritik}" in data["steps"][2]["prompt_de"]


def test_chain_endpoints_are_admin_only(editor_client, auth_client):
    for c in (editor_client, auth_client):
        assert c.get("/api/ai/chain").status_code == 403
        assert c.put("/api/ai/chain", json={"steps": []}).status_code == 403
        assert c.delete("/api/ai/chain").status_code == 403
        assert c.get("/api/ai/chain/defaults").status_code == 403
        assert c.post("/api/ai/chain/trial", json={"provider_id": 1, "text": "x"}).status_code == 403


@pytest.mark.parametrize("mutate,reason", [
    (lambda s: [], "empty"),
    (lambda s: [s[1], s[0], s[2]], "first_not_analyst"),
    (lambda s: [s[0], s[2]], "no_critic"),
    (lambda s: [s[0], s[1]], "last_not_merger"),
    (lambda s: [s[0], s[1], {**s[2], "role": "boss"}], "unknown_role"),
    (lambda s: [{**s[0], "prompt_en": "   "}, s[1], s[2]], "empty_prompt"),
    (lambda s: [{**s[0], "prompt_de": s[0]["prompt_de"] + " {bugmagnet_werte}"}, s[1], s[2]], "unknown_placeholder"),
    (lambda s: [{**x, "prompt_de": "Schritt {entwurf}"} for x in s], "no_requirement"),
    (lambda s: [{**s[0], "provider_id": 99999}, s[1], s[2]], "unknown_provider"),
])
def test_invalid_chains_are_rejected_with_reason(admin_client, mutate, reason):
    steps = _default_steps(admin_client)
    r = admin_client.put("/api/ai/chain", json={"steps": mutate(steps)})
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["code"] == "ai_chain_invalid"
    assert r.json()["detail"]["reason"] == reason
    assert admin_client.get("/api/ai/chain").json()["is_default"] is True


def test_unknown_placeholder_names_the_placeholder(admin_client):
    steps = _default_steps(admin_client)
    steps[1]["prompt_en"] += " {foo}"
    detail = admin_client.put("/api/ai/chain", json={"steps": steps}).json()["detail"]
    assert detail["detail"] == "{foo}" and detail["step"] == 1


def test_too_many_steps_rejected(admin_client):
    s = _default_steps(admin_client)
    r = admin_client.put("/api/ai/chain", json={"steps": [s[0]] + [s[1]] * 10 + [s[2]]})
    assert r.status_code == 422


def test_json_examples_in_prompts_are_allowed():
    # Geschweifte Klammern ohne bekannten Platzhalter (JSON-Beispiel) sind erlaubt und bleiben stehen
    text = 'Antworte so: {"categories": []} zu {anforderung}'
    assert prompts.render(text, {"anforderung": "A"}) == 'Antworte so: {"categories": []} zu A'
    assert prompts.placeholders_in(text) == ["anforderung"]


# ---------------------------------------------------------------------------
# Speichern, eigene Kette, Zuruecksetzen
# ---------------------------------------------------------------------------

def test_save_custom_chain_with_two_critics_and_step_provider(admin_client):
    pid = _make_provider(admin_client, name="Claude", kind="anthropic", model="claude-sonnet-5-5")
    s = _default_steps(admin_client)
    second = {**s[1], "name": "Fachexperte", "provider_id": pid, "max_tokens": 1024,
              "prompt_de": "Prüfe fachlich: {entwurf}\nVerlauf: {verlauf}"}
    r = admin_client.put("/api/ai/chain", json={"steps": [s[0], s[1], second, s[2]]})
    assert r.status_code == 200, r.text
    data = admin_client.get("/api/ai/chain").json()
    assert data["is_default"] is False
    assert [x["role"] for x in data["steps"]] == ["analyst", "critic", "critic", "merger"]
    assert data["steps"][2]["name"] == "Fachexperte"
    assert data["steps"][2]["provider_id"] == pid
    assert data["steps"][2]["max_tokens"] == 1024

    # Anbieter loeschen: Schritt faellt auf den gewaehlten Anbieter zurueck, Kette bleibt gueltig
    assert admin_client.delete(f"/api/ai/providers/{pid}").status_code == 204
    data = admin_client.get("/api/ai/chain").json()
    assert data["steps"][2]["provider_id"] is None
    assert admin_client.put("/api/ai/chain", json={"steps": data["steps"]}).status_code == 200


def test_reset_restores_default_and_defaults_endpoint(admin_client):
    s = _default_steps(admin_client)
    s[0]["prompt_de"] = "Eigener Prompt: {anforderung}"
    assert admin_client.put("/api/ai/chain", json={"steps": s}).status_code == 200
    assert admin_client.get("/api/ai/chain").json()["steps"][0]["prompt_de"] == "Eigener Prompt: {anforderung}"
    r = admin_client.delete("/api/ai/chain")
    assert r.status_code == 200 and r.json()["is_default"] is True
    assert r.json()["steps"][0]["prompt_de"] == prompts.ANALYST_DE
    d = admin_client.get("/api/ai/chain/defaults").json()
    assert set(d) == {"analyst", "critic", "merger"}
    assert d["critic"]["prompt_en"] == prompts.CRITIC_EN


# ---------------------------------------------------------------------------
# Datenklassen-Katalog
# ---------------------------------------------------------------------------

def test_datenklassen_text_lists_paths_and_values_and_is_capped():
    db = SessionLocal()
    try:
        root = DataNode(name="Zahlen")
        db.add(root)
        db.flush()
        child = DataNode(name="Ganzzahl", parent_id=root.id)
        db.add(child)
        db.flush()
        for i, v in enumerate(["0", "-1", "2147483648"] + [str(i) for i in range(20)]):
            db.add(DataNodeValue(node_id=child.id, value=v, sort_order=i))
        db.commit()
        text = ai_chain.datenklassen_text(db)
        assert "- Zahlen > Ganzzahl: 0 | -1 | 2147483648" in text
        assert "… (+11)" in text
        assert len(ai_chain.datenklassen_text(db, max_chars=20)) < 60
    finally:
        db.close()


def test_datenklassen_text_without_data_is_dash():
    db = SessionLocal()
    try:
        assert ai_chain.datenklassen_text(db) == "-"
    finally:
        db.close()


def test_parse_json_tolerates_code_fences_and_text():
    assert ai_chain.parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert ai_chain.parse_json('Hier: {"a": 1} fertig') == {"a": 1}
    assert ai_chain.parse_json("kein json") is None


# ---------------------------------------------------------------------------
# Probelauf
# ---------------------------------------------------------------------------

def test_trial_runs_chain_and_passes_results_between_steps(admin_client):
    pid = _make_provider(admin_client)
    db = SessionLocal()
    try:
        n = DataNode(name="Gewicht")
        db.add(n)
        db.flush()
        db.add(DataNodeValue(node_id=n.id, value="-1 kg"))
        db.commit()
    finally:
        db.close()
    fake = ScriptedAi(["ENTWURF-1", "KRITIK-1", "```json\n" + json.dumps(FINAL) + "\n```"])
    r = admin_client.post("/api/ai/chain/trial",
                          json={"provider_id": pid, "text": "Pakete bis 20 kg", "language": "de"})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["ok"] is True and data["code"] is None
    assert [s["role"] for s in data["steps"]] == ["analyst", "critic", "merger"]
    assert [s["output"] for s in data["steps"]][:2] == ["ENTWURF-1", "KRITIK-1"]
    assert data["result"] == FINAL
    assert data["total_tokens"] == 45

    analyst, critic, merger = fake.prompts
    assert "Pakete bis 20 kg" in analyst
    assert "- Gewicht: -1 kg" in analyst
    assert "Antworte auf Deutsch" in analyst
    assert "{" + "datenklassen}" not in analyst
    assert "ENTWURF-1" in critic
    assert "ENTWURF-1" in merger and "KRITIK-1" in merger
    assert '"categories"' in merger          # JSON-Beispiel bleibt erhalten
    assert fake.bodies[2].get("response_format") == {"type": "json_object"}
    assert "response_format" not in fake.bodies[0]

    db = SessionLocal()
    try:
        logs = db.query(AiCallLog).order_by(AiCallLog.id).all()
        assert [l.purpose for l in logs] == ["chain_trial"] * 3
        assert all("Pakete" not in (l.error_code or "") for l in logs)
    finally:
        db.close()


def test_trial_in_english_uses_english_prompts(admin_client):
    pid = _make_provider(admin_client)
    fake = ScriptedAi(["D", "C", json.dumps(FINAL)])
    r = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": "Parcels", "language": "en"})
    assert r.json()["ok"] is True
    assert "Answer in English" in fake.prompts[0]
    assert "Requirement:" in fake.prompts[0]


def test_trial_with_unsaved_draft_and_second_critic(admin_client):
    pid = _make_provider(admin_client)
    s = _default_steps(admin_client)
    extra = {**s[1], "name": "Zweiter Blick", "prompt_de": "Zweitkritik zu {entwurf}"}
    fake = ScriptedAi(["E", "K1", "K2", json.dumps(FINAL)])
    r = admin_client.post("/api/ai/chain/trial",
                          json={"provider_id": pid, "text": "T", "steps": [s[0], s[1], extra, s[2]]})
    assert r.json()["ok"] is True
    assert len(fake.prompts) == 4
    assert "K1" in fake.prompts[3] and "Zweiter Blick:\nK2" in fake.prompts[3]
    # Entwurf wird nicht gespeichert
    assert admin_client.get("/api/ai/chain").json()["is_default"] is True


def test_trial_step_provider_is_used(admin_client):
    main_id = _make_provider(admin_client)
    other_id = _make_provider(admin_client, name="Lokal", kind="openai_compatible", model="llama3.1",
                              base_url="http://127.0.0.1:11434/v1", api_key="")
    s = _default_steps(admin_client)
    s[1]["provider_id"] = other_id
    assert admin_client.put("/api/ai/chain", json={"steps": s}).status_code == 200
    fake = ScriptedAi(["E", "K", json.dumps(FINAL)])
    data = admin_client.post("/api/ai/chain/trial", json={"provider_id": main_id, "text": "T"}).json()
    assert [x["provider_name"] for x in data["steps"]] == ["GPT", "Lokal", "GPT"]
    assert [b["model"] for b in fake.bodies] == ["gpt-4o-mini", "llama3.1", "gpt-4o-mini"]


def test_trial_stops_on_provider_error_and_keeps_previous_steps(admin_client):
    pid = _make_provider(admin_client)
    ScriptedAi(["E", "K", "X"], fail_at=1)
    data = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": "T"}).json()
    assert data["ok"] is False
    assert data["code"] == "auth_failed"
    assert data["failed_step"] == 1
    assert [s["output"] for s in data["steps"]] == ["E"]


def test_trial_reports_bad_json_of_last_step(admin_client):
    pid = _make_provider(admin_client)
    ScriptedAi(["E", "K", "das ist kein JSON"])
    data = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": "T"}).json()
    assert data["ok"] is False and data["code"] == "bad_json" and data["failed_step"] == 2
    assert len(data["steps"]) == 3 and data["result"] is None


def test_trial_requires_approved_provider(admin_client):
    pid = _make_provider(admin_client, approved=False)
    fake = ScriptedAi(["E"])
    data = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": "T"}).json()
    assert data["ok"] is False and data["code"] == "provider_not_approved"
    assert fake.prompts == []


def test_trial_analysis_limit_applies_to_whole_chain(admin_client):
    pid = _make_provider(admin_client)
    assert admin_client.put("/api/ai/settings", json={"per_analysis": 20, "per_month": 0}).status_code == 200
    fake = ScriptedAi(["E", "K", json.dumps(FINAL)], tokens=(15, 10))
    data = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": "T"}).json()
    assert data["ok"] is False and data["code"] == "analysis_limit_reached"
    assert data["failed_step"] == 1 and len(fake.prompts) == 1


def test_trial_unknown_provider_is_404(admin_client):
    r = admin_client.post("/api/ai/chain/trial", json={"provider_id": 424242, "text": "T"})
    assert r.status_code == 404


def test_truncated_last_step_reports_truncated_instead_of_bad_json(admin_client):
    pid = _make_provider(admin_client)
    calls = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        last = len(calls) == 3
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"categories": [' if last else "E"},
                                                      "finish_reason": "length" if last else "stop"}],
                                         "usage": {"prompt_tokens": 10, "completion_tokens": 5}})

    prov.set_transport(httpx.MockTransport(handle))
    data = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": "T"}).json()
    assert data["ok"] is False and data["code"] == "truncated" and data["failed_step"] == 2


def test_truncation_flag_per_provider_format():
    cfg = prov.ProviderConfig(kind="anthropic", model="m", api_key="k")
    assert prov._parse(cfg, {"content": [{"type": "text", "text": "x"}], "stop_reason": "max_tokens"}).truncated
    cfg = prov.ProviderConfig(kind="gemini", model="m", api_key="k")
    assert prov._parse(cfg, {"candidates": [{"content": {"parts": [{"text": "x"}]}, "finishReason": "MAX_TOKENS"}]}).truncated
    cfg = prov.ProviderConfig(kind="openai", model="m", api_key="k")
    assert not prov._parse(cfg, {"choices": [{"message": {"content": "x"}, "finish_reason": "stop"}]}).truncated


def test_default_prompts_ask_for_compact_answers_and_verbatim_quotes():
    for chain in ("values", "rules"):
        p = prompts.prompts_for(chain)
        assert "kompaktem JSON" in p["merger"]["de"] and "compact JSON" in p["merger"]["en"]
        assert "ohne Auslassungspunkte" in p["merger"]["de"]
        assert "höchstens 10" in p["critic"]["de"]
    assert prompts.DEFAULT_MAX_TOKENS["merger"] == 8192
