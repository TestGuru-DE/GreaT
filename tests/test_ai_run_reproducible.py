"""KI-Laeufe nachvollziehbar wiederholen: Fingerabdruck der Kette je Lauf, Prompt-Fingerabdruck je Schritt."""
import json

from app.ai import chain as ai_chain
from app.ai.prompts import default_chain

from test_ai_runs import FINAL, ScriptedAi, _analysis, _clean, _provider, _start, inline  # noqa: F401


def test_chain_version_is_stable_and_sensitive():
    steps = default_chain("values")
    v = ai_chain.chain_version(steps, True, "de")
    assert v.startswith("standard:") and len(v) == len("standard:") + 12
    assert ai_chain.chain_version(default_chain("values"), True, "de") == v           # gleich bleibt gleich
    assert ai_chain.chain_version(steps, True, "en") != v                              # andere Sprache
    assert ai_chain.chain_version(steps, False, "de").startswith("custom:")
    changed = default_chain("values")
    changed[1].prompt_de += " Bitte knapp."
    assert ai_chain.chain_version(changed, False, "de").split(":")[1] != v.split(":")[1]
    changed = default_chain("values")
    changed[0].max_tokens += 1
    assert ai_chain.chain_version(changed, True, "de") != v
    assert ai_chain.chain_version(steps, True, "xx") == v                              # unbekannt -> de


def test_prompt_hash_depends_on_template_only():
    assert ai_chain.prompt_hash("A {anforderung}") == ai_chain.prompt_hash("A {anforderung}")
    assert ai_chain.prompt_hash("A {anforderung}") != ai_chain.prompt_hash("B {anforderung}")


def test_run_stores_chain_version_and_step_prompt_hashes(admin_client, editor_client, inline):  # noqa: F811
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)
    ScriptedAi(["ENTWURF", "KRITIK", json.dumps(FINAL, ensure_ascii=False)])
    run_id = _start(editor_client, aid, rid, pid).json()["id"]
    run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    # Fingerabdruck enthaelt die Temperatur je Schritt (Standard 0,2 des Anbieters)
    assert run["chain_version"] == ai_chain.chain_version(default_chain("values"), True, "de",
                                                          [0.2] * len(default_chain("values")))
    assert run["chain_changed"] is False
    steps = default_chain("values")
    assert [s["prompt_hash"] for s in run["steps"]] == [ai_chain.prompt_hash(s.prompt_de) for s in steps]
    assert [s["max_tokens"] for s in run["steps"]] == [s.max_tokens for s in steps]

    # Kette aendern: der alte Lauf meldet, dass er mit der heutigen Kette nicht gleich wiederholbar ist
    chain = admin_client.get("/api/ai/chain").json()["steps"]
    chain[1]["prompt_de"] += "\nAchte auf Grenzwerte."
    assert admin_client.put("/api/ai/chain", json={"steps": chain}).status_code == 200
    run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    assert run["chain_changed"] is True
    summary = [r for r in editor_client.get(f"/api/ai/analyses/{aid}").json().get("runs", []) if r["id"] == run_id]
    if summary:
        assert summary[0]["chain_version"] == run["chain_version"]

    # Zuruecksetzen auf die Standard-Kette: wieder gleich
    assert admin_client.delete("/api/ai/chain").status_code in (200, 204)
    assert editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()["chain_changed"] is False
