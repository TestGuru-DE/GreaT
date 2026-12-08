"""KI-Regeln werden vollstaendig ins Projekt uebernommen.

Fehlerbild aus dem Betrieb: Angenommene Constraints eines Regel-Laufs kamen nicht im Projekt an.
- Die KI haengte die Art an Wertenamen ("bis 20 kg (gültig)"), weil der Prompt die Werte so auflistete;
  bei der Uebernahme liess sich der Wert nicht finden, der Constraint wurde uebersprungen.
- Verschiedene Constraints mit gleichem Namen galten als doppelt; nur der erste wurde angelegt.

Es wird keine echte KI angesprochen (siehe test_ai_rules).
"""
import json

import pytest

from app import models
from app.ai import analysis_run
from app.database import SessionLocal
from app.models.ai import AiSuggestion, AiTrace
from app.models.decision_table_constraint import DecisionTableConstraint

from test_ai_rules import _clean, _rules_run, _set  # noqa: F401

NAMES = ("KI Namen", "KI Gleichnamig", "KI Alt")

SUFFIXED = {
    "constraints": [
        {"name": "Kein Sperrgut in die EU", "kind": "forbid",
         "if": [{"category": "Gewicht", "op": "eq", "values": ["über 20 kg (ungültig)"]},
                {"category": "Ziel", "op": "eq", "values": ["EU (gültig)"]}]},
        {"name": "Express nur Inland", "kind": "implies",
         "if": [{"category": "Versandart", "op": "eq", "values": ["Express (valid)"]}],
         "then": [{"category": "Ziel", "op": "eq", "values": ["Inland [gültig]"]}]},
        {"name": "Leichte Pakete", "kind": "forbid",
         "if": [{"category": "Gewicht", "op": "not_in", "values": ["bis 20 kg (Gültig)", "bis 5 kg (gueltig)"]},
                {"category": "Versandart", "op": "eq", "values": ["Express"]}]},
    ],
    "questions": [],
}

SAME_NAME = {
    "constraints": [
        {"name": "Kein Tarif", "kind": "forbid",
         "if": [{"category": "Gewicht", "values": ["über 20 kg"]}, {"category": "Ziel", "values": ["EU"]}]},
        {"name": "Kein Tarif", "kind": "forbid",
         "if": [{"category": "Gewicht", "values": ["über 20 kg"]}, {"category": "Versandart", "values": ["Express"]}]},
        {"name": "kein tarif", "kind": "forbid",
         "if": [{"category": "Ziel", "values": ["EU"]}, {"category": "Versandart", "values": ["Express"]}]},
        {"name": "Doppelt", "kind": "forbid",     # gleicher Inhalt wie der erste: wirklich doppelt
         "if": [{"category": "Ziel", "values": ["EU"]}, {"category": "Gewicht", "values": ["über 20 kg"]}]},
    ],
    "questions": [],
}


@pytest.fixture(autouse=True)
def _projects():
    def purge():
        db = SessionLocal()
        try:
            db.query(AiTrace).delete()
            ids = [p.id for p in db.query(models.Project).filter(models.Project.name.in_(NAMES))]
            db.query(DecisionTableConstraint).filter(DecisionTableConstraint.project_id.in_(ids)).delete()
            for p in db.query(models.Project).filter(models.Project.name.in_(NAMES)):
                db.delete(p)
            db.commit()
        finally:
            db.close()
    purge()
    yield
    purge()


def _accept_constraints(client, aid, rules):
    for s in rules["suggestions"]:
        if s["kind"] == "constraint":
            _set(client, aid, s["id"], status="accepted")


def _transfer(client, aid, source, rules, name):
    pid = client.post("/api/projects", json={"name": name}).json()["id"]
    r = client.post(f"/api/ai/analyses/{aid}/runs/{source['id']}/transfer",
                    json={"project_id": pid, "rules_run_id": rules["id"]})
    assert r.status_code == 200, r.text
    return pid, r.json()


def _constraints(pid):
    db = SessionLocal()
    try:
        cats = {c.id: c.name for c in db.query(models.Category).filter(models.Category.project_id == pid)}
        vals = {v.id: v.value for c in db.query(models.Category).filter(models.Category.project_id == pid)
                for v in c.values}
        out = {}
        for c in db.query(models.Constraint).filter(models.Constraint.project_id == pid):
            assert c.is_valid
            out[c.name] = (json.loads(c.expression_json), cats, vals)
        return out
    finally:
        db.close()


def _atoms(node, cats, vals):
    """Bedingung als Menge von (Kategorie, op, Werte) zum Vergleichen."""
    if node["op"] == "and":
        return {a for x in node["args"] for a in _atoms(x, cats, vals)}
    ids = node.get("value_ids") or [node["value_id"]]
    return {(cats[node["category_id"]], node["op"], tuple(sorted(vals[i] for i in ids)))}


# ---------------------------------------------------------------------------
# Wertenamen mit angehaengter Art
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    ("bis 2 kg (gültig)", "bis 2 kg"),
    ("bis 2 kg (ungültig)", "bis 2 kg"),
    ("bis 2 kg (gueltig)", "bis 2 kg"),
    ("bis 2 kg (UNGUELTIG)", "bis 2 kg"),
    ("bis 2 kg (valid)", "bis 2 kg"),
    ("bis 2 kg (invalid)", "bis 2 kg"),
    ("2 kg (Grenzwert)", "2 kg"),
    ("2 kg (boundary)", "2 kg"),
    ("Inland [gültig]", "Inland"),
    ("Inland  (gültig)  ", "Inland"),
    ("Null (0)", "Null (0)"),                          # echte Klammern im Namen bleiben
    ("Positiv, > 2 kg und <= 5 kg", "Positiv, > 2 kg und <= 5 kg"),
    ("gültig", "gültig"),                              # ein Wert, der so heisst, bleibt
    ("(gültig) am Anfang", "(gültig) am Anfang"),
    ("", ""),
])
def test_strip_kind_suffix(raw, expected):
    assert analysis_run.strip_kind_suffix(raw) == expected


def test_prompt_lists_values_without_kind_suffix(admin_client, editor_client):
    _, _, _, fake = _rules_run(admin_client, editor_client, rules=SUFFIXED)
    prompt = fake.prompts[0]
    assert "(gültig)" not in prompt and "(ungültig)" not in prompt
    assert "- Gewicht: gültig: bis 20 kg [Unterklassen: bis 5 kg" in prompt
    assert "; ungültig: über 20 kg" in prompt
    assert "- Ziel: gültig: Inland | EU" in prompt


def test_suffixed_value_names_are_resolved_without_problem(admin_client, editor_client):
    _, _, rules, _ = _rules_run(admin_client, editor_client, rules=SUFFIXED)
    cons = {s["name"]: s for s in rules["suggestions"] if s["kind"] == "constraint"}
    assert set(cons) == {"Kein Sperrgut in die EU", "Express nur Inland", "Leichte Pakete"}
    for s in cons.values():
        assert not s.get("problem"), s
    data = json.loads(cons["Kein Sperrgut in die EU"]["data_json"]) if "data_json" in cons["Kein Sperrgut in die EU"] \
        else None
    if data is not None:
        assert data["if"][0]["values"] == ["über 20 kg"]


def test_suffixed_constraints_are_transferred_completely(admin_client, editor_client):
    aid, source, rules, _ = _rules_run(admin_client, editor_client, rules=SUFFIXED)
    _accept_constraints(editor_client, aid, rules)
    pid, out = _transfer(editor_client, aid, source, rules, "KI Namen")
    assert out["constraints_created"] == 3 and out["constraints_skipped"] == 0, out
    assert not [w for w in out["warnings"] if w.startswith("constraint_")]
    cons = _constraints(pid)
    ast, cats, vals = cons["Kein Sperrgut in die EU"]
    assert _atoms(ast["condition"], cats, vals) == {("Gewicht", "eq", ("über 20 kg",)), ("Ziel", "eq", ("EU",))}
    ast, cats, vals = cons["Express nur Inland"]
    assert ast["kind"] == "implies"
    assert _atoms(ast["consequence"], cats, vals) == {("Ziel", "eq", ("Inland",))}
    ast, cats, vals = cons["Leichte Pakete"]
    assert ("Gewicht", "not_in", ("bis 20 kg", "bis 5 kg")) in _atoms(ast["condition"], cats, vals)


def test_already_stored_suffixed_suggestions_transfer_after_fix(admin_client, editor_client):
    """Laeufe von vor der Korrektur: die Vorschlaege tragen den Zusatz noch im gespeicherten Wertenamen."""
    aid, source, rules, _ = _rules_run(admin_client, editor_client, rules=SAME_NAME)
    db = SessionLocal()
    try:
        s = db.query(AiSuggestion).filter(AiSuggestion.run_id == rules["id"], AiSuggestion.kind == "constraint") \
            .order_by(AiSuggestion.position).first()
        data = json.loads(s.data_json)
        data["if"] = [{"category": "Gewicht", "op": "eq", "values": ["über 20 kg (ungültig)"]},
                      {"category": "Ziel", "op": "eq", "values": ["EU (gültig)"]}]
        s.data_json = json.dumps(data, ensure_ascii=False)
        s.problem = "unknown_value:Gewicht=über 20 kg (ungültig)"
        db.commit()
    finally:
        db.close()
    _accept_constraints(editor_client, aid, rules)
    pid, out = _transfer(editor_client, aid, source, rules, "KI Alt")
    assert "constraint_unresolved:Kein Tarif" not in out["warnings"]
    ast, cats, vals = _constraints(pid)["Kein Tarif"]
    assert _atoms(ast["condition"], cats, vals) == {("Gewicht", "eq", ("über 20 kg",)), ("Ziel", "eq", ("EU",))}


# ---------------------------------------------------------------------------
# Gleichnamige Constraints
# ---------------------------------------------------------------------------

def test_constraints_with_same_name_but_different_content_are_all_transferred(admin_client, editor_client):
    aid, source, rules, _ = _rules_run(admin_client, editor_client, rules=SAME_NAME)
    _accept_constraints(editor_client, aid, rules)
    pid, out = _transfer(editor_client, aid, source, rules, "KI Gleichnamig")
    assert out["constraints_created"] == 3 and out["constraints_skipped"] == 1, out
    assert out["warnings"] == ["constraint_exists:Doppelt"]
    cons = _constraints(pid)
    assert set(cons) == {"Kein Tarif", "Kein Tarif (2)", "kein tarif (3)"}
    conds = [frozenset(_atoms(a["condition"], c, v)) for a, c, v in cons.values()]
    assert len(set(conds)) == 3
    # Erneute Uebernahme: alles vorhanden, nichts doppelt
    again = editor_client.post(f"/api/ai/analyses/{aid}/runs/{source['id']}/transfer",
                               json={"project_id": pid, "rules_run_id": rules["id"]}).json()
    assert again["constraints_created"] == 0 and again["constraints_skipped"] == 4
    assert len(_constraints(pid)) == 3


def test_dry_run_preview_counts_same_named_constraints(admin_client, editor_client):
    aid, source, rules, _ = _rules_run(admin_client, editor_client, rules=SAME_NAME)
    _accept_constraints(editor_client, aid, rules)
    pid = editor_client.post("/api/projects", json={"name": "KI Gleichnamig"}).json()["id"]
    r = editor_client.post(f"/api/ai/analyses/{aid}/runs/{source['id']}/transfer",
                           json={"project_id": pid, "rules_run_id": rules["id"], "dry_run": True}).json()
    assert r["constraints_created"] == 3
    assert _constraints(pid) == {}


def test_transferred_constraints_take_effect_in_generation(admin_client, editor_client):
    """Die uebernommenen Constraints wirken bei der Generierung mit "Regeln anwenden"."""
    aid, source, rules, _ = _rules_run(admin_client, editor_client, rules=SUFFIXED)
    _accept_constraints(editor_client, aid, rules)
    pid, _ = _transfer(editor_client, aid, source, rules, "KI Namen")
    for strategy in ("each", "pairwise"):
        r = editor_client.post(f"/api/projects/{pid}/generate", json={"strategy": strategy, "apply_rules": True})
        assert r.status_code in (200, 201), r.text
        gid = r.json()["generation_id"]
        tcs = [tc["assignments"] for tc in
               editor_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]]
        assert tcs
        for tc in tcs:
            assert not (tc.get("Gewicht") == "über 20 kg" and tc.get("Ziel") == "EU"), (strategy, tc)
            if tc.get("Versandart") == "Express":
                assert tc.get("Ziel") == "Inland", (strategy, tc)
