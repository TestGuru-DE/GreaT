"""KI-Analyse, zweiter Schritt: Unterklassen, Regeln/Constraints und Entscheidungstabelle aus geprueften Werten.

Es wird keine echte KI angesprochen: Der HTTP-Transport der Anbieter-Schicht ist ersetzt.
"""
import json

import httpx
import pytest

from app.ai import analysis_run
from app.ai import providers as prov
from app.database import SessionLocal
from app.models import AppState
from app.models.ai import (AiAgentStep, AiAnalysis, AiCallLog, AiProvider, AiProviderUser, AiRequirement,
                           AiRun, AiSuggestion)

TEXT = ("Pakete bis 20 kg kosten im Inland 6,99 EUR, in die EU 13,99 EUR. Sperrgut über 20 kg geht nicht "
        "in die EU. Express gibt es nur im Inland.")

VALUES = {
    "categories": [
        {"name": "Gewicht", "source": "Pakete bis 20 kg", "values": [
            {"value": "bis 20 kg", "kind": "valid", "source": "bis 20 kg", "children": [
                {"value": "bis 5 kg", "kind": "valid", "source": "erfunden"},
                {"value": "bis 5 kg", "kind": "valid"},
                {"value": "bis 20 kg", "kind": "valid"},
                {"value": "5 bis 20 kg", "kind": "boundary"},
            ]},
            {"value": "über 20 kg", "kind": "invalid", "source": "Sperrgut über 20 kg"},
        ]},
        {"name": "Ziel", "values": [{"value": "Inland", "kind": "valid", "source": "im Inland"},
                                    {"value": "EU", "kind": "valid", "source": "in die EU"},
                                    {"value": "Welt", "kind": "valid"}]},
        {"name": "Versandart", "values": ["Standard", "Express"]},
        {"name": "Preis", "values": ["6,99 EUR", "13,99 EUR"]},
    ],
    "questions": [],
}

RULES = {
    "constraints": [
        {"name": "Kein Sperrgut in die EU", "kind": "forbid", "source": "Sperrgut über 20 kg geht nicht in die EU",
         "if": [{"category": "gewicht", "op": "eq", "values": ["ÜBER 20 KG"]}, {"category": "Ziel", "values": ["EU"]}],
         "then": [{"category": "Preis", "values": ["6,99 EUR"]}]},
        {"kind": "Wenn-Dann", "source": "Express gibt es nur im Inland",
         "if": [{"category": "Versandart", "op": "eq", "values": ["Express"]}],
         "then": [{"category": "Ziel", "op": "eq", "values": ["Inland"]}]},
        {"name": "Welt", "kind": "forbid", "if": [{"category": "Ziel", "values": ["Welt"]}]},
        {"name": "Unbekannte Kategorie", "kind": "forbid", "if": [{"category": "Farbe", "values": ["rot"]}]},
        {"name": "Ohne Folge", "kind": "implies", "if": [{"category": "Ziel", "values": ["EU"]}], "then": []},
        {"name": "Leer", "kind": "forbid", "if": []},
        {"name": "Unterklasse", "kind": "forbid", "if": [{"category": "Gewicht", "values": ["bis 5 kg", "5 bis 20 kg"]}]},
        "kein Objekt",
    ],
    "decision_table": {
        "causes": [{"name": "Paket bis 20 kg", "source": "Pakete bis 20 kg"}, "Ziel Inland", "Ziel EU",
                   "paket bis 20 KG", ""],
        "effects": ["Preis 6,99 EUR", {"name": "Preis 13,99 EUR"}, "Ziel Inland"],
        "constraints": [
            {"type": "e", "causes": ["Ziel Inland", "Ziel EU"], "source": "in die EU"},
            {"type": "O", "causes": ["Ziel Inland", "Unbekannt"]},
            {"type": "R", "from": "Ziel EU", "to": "Paket bis 20 kg"},
            {"type": "M", "from": "Preis 6,99 EUR", "to": "Preis 13,99 EUR"},
            {"type": "M", "from": "Ziel Inland", "to": "Preis 6,99 EUR"},
            {"type": "Q", "causes": ["Ziel Inland", "Ziel EU"]},
        ],
        "rules": [
            {"causes": {"Paket bis 20 kg": "ja", "Ziel Inland": "ja", "Ziel EU": "nein"},
             "effects": {"Preis 6,99 EUR": "X", "Preis 13,99 EUR": "-"}, "source": "im Inland 6,99 EUR"},
            {"causes": {"Paket bis 20 kg": True, "Ziel Inland": "N", "Ziel EU": "J"},
             "effects": {"Preis 13,99 EUR": "x"}},
            {"causes": {"Paket bis 20 kg": "-", "Ziel Inland": "egal"}, "effects": {"Preis 6,99 EUR": "-"}},
            {"causes": {"Paket bis 20 kg": "nein", "Preis 6,99 EUR": "ja"}, "effects": {"Preis 13,99 EUR": "X"}},
        ],
    },
    "questions": ["Gilt Express auch für Sperrgut?"],
}


@pytest.fixture(autouse=True)
def _clean():
    def purge():
        db = SessionLocal()
        try:
            for model in (AiSuggestion, AiRun, AiRequirement, AiAnalysis, AiAgentStep, AiCallLog, AiProviderUser,
                          AiProvider):
                db.query(model).delete()
            db.query(AppState).filter(AppState.key.like("ai_limit_%")).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()
    purge()
    analysis_run.spawn = lambda fn: fn()
    yield
    prov.set_transport(None)
    analysis_run.spawn = analysis_run._thread_spawn
    purge()


class ScriptedAi:
    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts: list[str] = []
        prov.set_transport(httpx.MockTransport(self.handle))

    def handle(self, request):
        body = json.loads(request.content)
        self.prompts.append(body["messages"][-1]["content"])
        text = self.replies[min(len(self.prompts) - 1, len(self.replies) - 1)]
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}],
                                         "usage": {"prompt_tokens": 10, "completion_tokens": 5}})


def _provider(client, **over):
    data = {"name": "Lokal", "kind": "openai_compatible", "model": "llama3.1", "base_url": "http://127.0.0.1:1/v1",
            "approved": True, "available_to_all": True}
    data.update(over)
    r = client.post("/api/ai/providers", json=data)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _values_run(admin_client, editor_client, result=VALUES):
    pid = _provider(admin_client)
    aid = editor_client.post("/api/ai/analyses", json={"title": "Porto"}).json()["id"]
    editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"title": "Story", "text": TEXT})
    rid = editor_client.get(f"/api/ai/analyses/{aid}").json()["requirements"][0]["id"]
    ScriptedAi(["E", "K", result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)])
    run_id = editor_client.post(f"/api/ai/analyses/{aid}/runs", json={"requirement_id": rid, "provider_id": pid}).json()["id"]
    return pid, aid, editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()


def _set(client, aid, sid, **data):
    r = client.put(f"/api/ai/analyses/{aid}/suggestions/{sid}", json=data)
    assert r.status_code == 200, r.text
    return r.json()


def _accept_all_except(client, aid, run, rejected=()):
    out = run
    for s in run["suggestions"]:
        if s["kind"] == "value" and s["name"] not in rejected:
            out = _set(client, aid, s["id"], status="accepted")
    for s in run["suggestions"]:
        if s["name"] in rejected:
            out = _set(client, aid, s["id"], status="rejected")
    return out


def _by_name(run):
    return {(s["kind"], s["name"]): s for s in run["suggestions"]}


# ---------------------------------------------------------------------------
# Unterklassen (Verfeinerung)
# ---------------------------------------------------------------------------

def test_children_become_refinements_with_cascade(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client)
    s = _by_name(run)
    parent = s[("value", "bis 20 kg")]
    kids = [x for x in run["suggestions"] if x["parent_id"] == parent["id"]]
    assert [k["name"] for k in kids] == ["bis 5 kg", "5 bis 20 kg"]          # doppelt/gleich Elternwert entfaellt
    assert kids[1]["value_kind"] == "valid" and kids[0]["quote_start"] is None   # Unterklassen sind nie Grenzwerte
    assert {k["value_group"] for k in kids} == {"ec"}
    # Unterklasse annehmen nimmt Wert und Kategorie mit an
    out = _set(editor_client, aid, kids[0]["id"], status="accepted")
    st = {x["id"]: x["status"] for x in out["suggestions"]}
    assert st[parent["id"]] == "accepted" and st[s[("category", "Gewicht")]["id"]] == "accepted"
    # Kategorie ablehnen lehnt Werte und Unterklassen ab
    out = _set(editor_client, aid, s[("category", "Gewicht")]["id"], status="rejected")
    st = {x["id"]: x["status"] for x in out["suggestions"]}
    assert st[kids[0]["id"]] == "rejected" and st[kids[1]["id"]] == "rejected" and st[parent["id"]] == "rejected"


# ---------------------------------------------------------------------------
# Katalog der geprueften Werte
# ---------------------------------------------------------------------------

def test_catalog_contains_only_accepted_values(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client)
    run = _accept_all_except(editor_client, aid, run, rejected=("Welt", "5 bis 20 kg"))
    assert run["accepted_categories"] == 4
    db = SessionLocal()
    try:
        cat = analysis_run.accepted_catalog(db, db.get(AiRun, run["id"]))
    finally:
        db.close()
    assert [c["name"] for c in cat] == ["Gewicht", "Ziel", "Versandart", "Preis"]
    assert [v["name"] for v in cat[1]["values"]] == ["Inland", "EU"]
    assert cat[0]["values"][0]["children"] == [{"name": "bis 5 kg", "kind": "valid"}]
    text = analysis_run.catalog_text(cat, "de")
    assert "- Gewicht: gültig: bis 20 kg [Unterklassen: bis 5 kg]; ungültig: über 20 kg" in text
    assert "(gültig)" not in text
    assert "Welt" not in text
    assert "- Gewicht: valid: bis 20 kg [sub-classes: bis 5 kg]; invalid: über 20 kg" in analysis_run.catalog_text(cat, "en")


# ---------------------------------------------------------------------------
# Regel-Lauf
# ---------------------------------------------------------------------------

def _rules_run(admin_client, editor_client, rules=RULES, rejected=("Welt",)):
    pid, aid, run = _values_run(admin_client, editor_client)
    run = _accept_all_except(editor_client, aid, run, rejected=rejected)
    fake = ScriptedAi(["RE", "RK", json.dumps(rules, ensure_ascii=False)])
    r = editor_client.post(f"/api/ai/analyses/{aid}/runs/{run['id']}/rules", json={"provider_id": pid})
    assert r.status_code == 202, r.text
    assert r.json()["kind"] == "rules" and r.json()["source_run_id"] == run["id"]
    return aid, run, editor_client.get(f"/api/ai/analyses/{aid}/runs/{r.json()['id']}").json(), fake


def test_rules_run_uses_reviewed_catalog_and_own_chain(admin_client, editor_client):
    aid, source, rules, fake = _rules_run(admin_client, editor_client)
    assert rules["status"] == "done", rules
    assert rules["input_text"] == TEXT and rules["requirement_title"] == "Story"
    assert "Die Kategorien und Werte (Äquivalenzklassen) der Anforderung sind bereits geprüft" in fake.prompts[0]
    assert "- Ziel: gültig: Inland | EU" in fake.prompts[0] and "Welt" not in fake.prompts[0]
    assert [c["name"] for c in rules["context"]] == ["Gewicht", "Ziel", "Versandart", "Preis"]
    assert rules["questions"] == ["Gilt Express auch für Sperrgut?"]
    again = editor_client.get(f"/api/ai/analyses/{aid}/runs/{source['id']}").json()
    assert [r["id"] for r in again["rule_runs"]] == [rules["id"]]


def test_constraints_are_resolved_and_problems_flagged(admin_client, editor_client):
    _, _, rules, _ = _rules_run(admin_client, editor_client)
    cons = [s for s in rules["suggestions"] if s["kind"] == "constraint"]
    assert [c["name"] for c in cons] == ["Kein Sperrgut in die EU", "Versandart = Express", "Welt",
                                         "Unbekannte Kategorie", "Unterklasse"]
    first = cons[0]
    assert first["data"] == {"kind": "forbid", "then": [], "if": [
        {"category": "Gewicht", "op": "eq", "values": ["über 20 kg"]},
        {"category": "Ziel", "op": "eq", "values": ["EU"]}]}
    assert first["problem"] is None and first["quote_start"] is not None
    assert cons[1]["data"]["kind"] == "implies"
    assert cons[1]["data"]["then"] == [{"category": "Ziel", "op": "eq", "values": ["Inland"]}]
    assert cons[2]["problem"] == "unknown_value:Ziel=Welt"            # abgelehnter Wert
    assert cons[3]["problem"] == "unknown_category:Farbe"
    assert cons[4]["data"]["if"][0]["op"] == "in" and cons[4]["problem"] is None   # Unterklassen zaehlen als Werte


def test_decision_table_roles_and_rows(admin_client, editor_client):
    _, _, rules, _ = _rules_run(admin_client, editor_client)
    roles = [(s["name"], s["data"]["role"]) for s in rules["suggestions"] if s["kind"] == "dt_role"]
    # eigene Namen, nicht an Kategorien gebunden; doppelte Namen zaehlen einmal (erste Rolle gilt)
    assert roles == [("Paket bis 20 kg", "cause"), ("Ziel Inland", "cause"), ("Ziel EU", "cause"),
                     ("Preis 6,99 EUR", "effect"), ("Preis 13,99 EUR", "effect")]
    rows = [s for s in rules["suggestions"] if s["kind"] == "dt_rule"]
    assert [r["name"] for r in rows] == ["R1", "R2", "R3"]                           # Zeile nur mit "-" entfaellt
    assert rows[0]["data"] == {"causes": {"Paket bis 20 kg": "ja", "Ziel Inland": "ja", "Ziel EU": "nein"},
                               "effects": {"Preis 6,99 EUR": "X", "Preis 13,99 EUR": "-"}}
    assert rows[0]["quote_start"] is not None and rows[0]["problem"] is None
    assert rows[1]["data"]["causes"] == {"Paket bis 20 kg": "ja", "Ziel Inland": "nein", "Ziel EU": "ja"}
    assert rows[2]["problem"] == "unknown_condition:Preis 6,99 EUR"                # Wirkung als Ursache
    assert rows[2]["data"]["effects"] == {"Preis 13,99 EUR": "X"}


def test_decision_table_constraints(admin_client, editor_client):
    _, _, rules, _ = _rules_run(admin_client, editor_client)
    cons = [s for s in rules["suggestions"] if s["kind"] == "dt_constraint"]
    # O mit nur einer bekannten Ursache, M mit Ursache und unbekannter Typ Q entfallen
    assert [c["name"] for c in cons] == ["E: Ziel Inland | Ziel EU", "R: Ziel EU → Paket bis 20 kg",
                                         "M: Preis 6,99 EUR → Preis 13,99 EUR"]
    assert cons[0]["data"] == {"type": "E", "targets": ["Ziel Inland", "Ziel EU"]}
    assert cons[0]["quote_start"] is not None
    assert cons[2]["data"] == {"type": "M", "from": "Preis 6,99 EUR", "to": "Preis 13,99 EUR"}


def test_decision_table_cascade_and_role_edit(admin_client, editor_client):
    aid, _, rules, _ = _rules_run(admin_client, editor_client)
    s = {(x["kind"], x["name"]): x for x in rules["suggestions"]}
    out = _set(editor_client, aid, s[("dt_rule", "R1")]["id"], status="accepted")
    st = {(x["kind"], x["name"]): x["status"] for x in out["suggestions"]}
    assert st[("dt_role", "Ziel Inland")] == st[("dt_role", "Ziel EU")] == st[("dt_role", "Preis 6,99 EUR")] \
        == "accepted"
    assert st[("dt_role", "Preis 13,99 EUR")] == "open"                            # "-" verwendet die Wirkung nicht
    out = _set(editor_client, aid, s[("dt_constraint", "M: Preis 6,99 EUR → Preis 13,99 EUR")]["id"],
               status="accepted")
    st = {(x["kind"], x["name"]): x["status"] for x in out["suggestions"]}
    assert st[("dt_role", "Preis 13,99 EUR")] == "accepted"                        # Constraint nimmt Rollen mit
    out = _set(editor_client, aid, s[("dt_role", "Ziel EU")]["id"], status="rejected")
    st = {(x["kind"], x["name"]): x["status"] for x in out["suggestions"]}
    assert st[("dt_rule", "R1")] == st[("dt_rule", "R2")] == "rejected" and st[("dt_rule", "R3")] == "open"
    assert st[("dt_constraint", "E: Ziel Inland | Ziel EU")] == "rejected"
    assert st[("dt_constraint", "M: Preis 6,99 EUR → Preis 13,99 EUR")] == "accepted"
    out = _set(editor_client, aid, s[("dt_role", "Preis 6,99 EUR")]["id"], role="cause")
    role = next(x for x in out["suggestions"] if x["id"] == s[("dt_role", "Preis 6,99 EUR")]["id"])
    assert role["data"]["role"] == "cause" and role["edited"] is True
    out = _set(editor_client, aid, s[("constraint", "Welt")]["id"], name="Kein Weltversand")
    assert any(x["name"] == "Kein Weltversand" and x["edited"] for x in out["suggestions"])


def test_rules_run_preconditions(admin_client, editor_client):
    pid, aid, run = _values_run(admin_client, editor_client)
    url = f"/api/ai/analyses/{aid}/runs/{run['id']}/rules"
    r = editor_client.post(url, json={"provider_id": pid})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "no_accepted_values"
    # nur Kategorie angenommen, kein Wert (Werte vorher abgelehnt): zaehlt nicht
    for x in run["suggestions"]:
        if x["kind"] == "value":
            _set(editor_client, aid, x["id"], status="rejected")
    _set(editor_client, aid, _by_name(run)[("category", "Ziel")]["id"], status="accepted")
    assert editor_client.post(url, json={"provider_id": pid}).json()["detail"]["code"] == "no_accepted_values"
    _set(editor_client, aid, _by_name(run)[("value", "EU")]["id"], status="accepted")
    cloud = _provider(admin_client, name="GPT", kind="openai", model="gpt-4o-mini", base_url=None,
                      api_key="sk-1234567890abc")
    assert editor_client.post(url, json={"provider_id": cloud}).json()["detail"]["code"] == "privacy_ack_required"
    ScriptedAi(["E", "K", "{}"])
    rules_id = editor_client.post(url, json={"provider_id": pid}).json()["id"]
    r = editor_client.post(f"/api/ai/analyses/{aid}/runs/{rules_id}/rules", json={"provider_id": pid})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "source_run_not_done"
    assert editor_client.post(f"/api/ai/analyses/{aid}/runs/999999/rules", json={"provider_id": pid}).status_code == 404


def test_failed_values_run_cannot_derive_rules(admin_client, editor_client):
    pid, aid, run = _values_run(admin_client, editor_client, result='["keine", "Kategorien"]')
    assert run["status"] == "failed"
    r = editor_client.post(f"/api/ai/analyses/{aid}/runs/{run['id']}/rules", json={"provider_id": pid})
    assert r.json()["detail"]["code"] == "source_run_not_done"


def test_deleting_values_run_keeps_rules_run(admin_client, editor_client):
    aid, source, rules, _ = _rules_run(admin_client, editor_client)
    assert editor_client.delete(f"/api/ai/analyses/{aid}/runs/{source['id']}").status_code == 204
    kept = editor_client.get(f"/api/ai/analyses/{aid}/runs/{rules['id']}").json()
    assert kept["source_run_id"] is None and kept["context"][0]["name"] == "Gewicht"


def test_viewer_cannot_derive_rules(admin_client, editor_client):
    import sys
    conftest = next(m for n, m in list(sys.modules.items()) if n.split(".")[-1] == "conftest"
                    and hasattr(m, "_make_token_client"))
    viewer = conftest._make_token_client("viewerrules", "viewer")
    pid, aid, run = _values_run(admin_client, editor_client)
    assert viewer.post(f"/api/ai/analyses/{aid}/runs/{run['id']}/rules", json={"provider_id": pid}).status_code == 403


# ---------------------------------------------------------------------------
# Zweite Kette in den Einstellungen
# ---------------------------------------------------------------------------

def test_rules_chain_is_separate_and_needs_categories(admin_client):
    values = admin_client.get("/api/ai/chain").json()
    rules = admin_client.get("/api/ai/chain", params={"chain": "rules"}).json()
    assert values["chain"] == "values" and rules["chain"] == "rules" and rules["is_default"] is True
    assert "{kategorien}" in rules["steps"][0]["prompt_de"] and "{kategorien}" not in values["steps"][0]["prompt_de"]
    assert "kategorien" in rules["placeholders"]
    assert '"children"' in values["steps"][-1]["prompt_de"]
    defaults = admin_client.get("/api/ai/chain/defaults", params={"chain": "rules"}).json()
    assert "decision_table" in defaults["merger"]["prompt_en"]

    steps = rules["steps"]
    no_cat = [dict(s, prompt_de=s["prompt_de"].replace("{kategorien}", "-"),
                   prompt_en=s["prompt_en"].replace("{kategorien}", "-")) for s in steps]
    r = admin_client.put("/api/ai/chain", params={"chain": "rules"}, json={"steps": no_cat})
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "no_categories"
    # die values-Kette braucht {kategorien} nicht
    assert admin_client.put("/api/ai/chain", json={"steps": values["steps"]}).status_code == 200

    changed = [dict(s, name=f"Regel {i}") for i, s in enumerate(steps)]
    assert admin_client.put("/api/ai/chain", params={"chain": "rules"}, json={"steps": changed}).json()["is_default"] is False
    assert admin_client.get("/api/ai/chain").json()["steps"][0]["name"] == ""      # values unberuehrt
    assert admin_client.delete("/api/ai/chain", params={"chain": "rules"}).json()["is_default"] is True
    assert admin_client.get("/api/ai/chain", params={"chain": "x"}).status_code == 422


def test_rules_chain_trial_with_categories(admin_client):
    pid = _provider(admin_client)
    fake = ScriptedAi(["RE", "RK", json.dumps({"constraints": []})])
    r = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": "Text", "chain": "rules",
                                                       "categories": "- Ziel: Inland | EU"})
    assert r.status_code == 200 and r.json()["ok"] is True
    assert "- Ziel: Inland | EU" in fake.prompts[0]
