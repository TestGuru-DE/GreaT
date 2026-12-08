"""Echte Generierungslaeufe: jede Methode mit Regeln und Constraints ueber die API.

Geprueft wird gegen die Definition (tests/combinatorics_oracle.py):
- apply_rules=true: kein Testfall verletzt eine Regel (Verboten, Abhaengig, Kombinieren)
  oder einen logischen Constraint; die Abdeckung der Methode bleibt fuer alle unter den
  Regeln moeglichen Tupel erhalten (Each Choice/Linear/Risiko/MC/DC: jeder Wert,
  Pairwise: jedes Paar, 3-wise: jedes Tripel, All: jede gueltige Kombination).
- apply_rules=false: nichts wird gefiltert, ein Hinweis nennt Regeln UND Constraints.
- Fehlerwerte (single_error): hoechstens einer je Testfall, jeder genau so geprueft.
- Ergebnis-Kategorien werden nicht kombiniert (leer im Testfall).

Reihenfolge in der Generierung (api_generate.generate): Regel-Engine aus Regeln und
Constraints -> Methode erzeugt regelbewusst -> Fehlerwert-Testfaelle -> Nachfilterung
(Kombinieren, Verboten, Abhaengig, Constraints) -> Sortierung -> Limit.
"""
import json

import pytest

from app import models
from app.database import SessionLocal
from combinatorics_oracle import _AstHelper, build_engine, is_valid, missing_tuples

VALID = {
    "Zahlart": ["Rechnung", "PayPal", "Karte"],
    "Versand": ["Standard", "Express", "Spedition"],
    "Gewicht": ["leicht", "mittel", "schwer"],
    "Land": ["DE", "EU", "Welt"],
}
ERRORS = {"Zahlart": ["Karte abgelaufen"], "Gewicht": ["negativ"]}
DEFAULTS = {"Gewicht": "mittel", "Land": "DE"}
RESULT = ("Erwartung", ["angenommen", "abgelehnt"])

# Regeln (klassisch) und Constraints in Namensform; dieselbe Spezifikation dient als Orakel.
RULES = [
    ("F", "Versand", "Spedition", "Gewicht", "leicht"),          # Verboten
    ("D", "Gewicht", "schwer", "Versand", "Spedition"),           # Abhaengig (Wenn-Dann)
    ("C", "Land", "Welt", "Zahlart", ["Rechnung", "Karte"]),      # Kombinieren
]
CONSTRAINTS = [
    ("Express nicht in die Welt", lambda h: {"kind": "forbid", "condition": {
        "op": "and", "args": [h.eq("Versand", "Express"), h.isin("Land", ["Welt"])]}}),
    ("EU ohne Spedition nur mit Rechnung", lambda h: {"kind": "implies", "condition": {
        "op": "and", "args": [h.eq("Land", "EU"), {"op": "not", "arg": h.eq("Versand", "Spedition")}]},
        "consequence": h.notin("Zahlart", ["PayPal", "Karte"])}),
]

STRATEGIES = [("each", None, 1), ("pairwise", None, 2), ("t_wise", 3, 3), ("all", None, 99),
              ("mcdc", None, 1), ("risk_based", None, 1), ("linear", None, 1)]


@pytest.fixture
def project():
    db = SessionLocal()
    p = models.Project(name="Regelmatrix")
    db.add(p)
    db.flush()
    cat_ids, val_ids = {}, {}
    model = {c: VALID[c] + ERRORS.get(c, []) for c in VALID}
    for i, (cat, vals) in enumerate(model.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        cat_ids[cat] = c.id
        for j, v in enumerate(vals):
            val = models.Value(category_id=c.id, value=v, order_index=j, allowed=v not in ERRORS.get(cat, []),
                               is_default=DEFAULTS.get(cat) == v, risk_weight=j + 1)
            db.add(val)
            db.flush()
            val_ids[(c.id, v)] = val.id
    res = models.Category(project_id=p.id, name=RESULT[0], order_index=9, is_result=True)
    db.add(res)
    db.flush()
    for j, v in enumerate(RESULT[1]):
        db.add(models.Value(category_id=res.id, value=v, order_index=j))
    for kind, ic, iv, tc, tv in RULES:
        db.add(models.Rule(project_id=p.id, type={"F": "exclude", "D": "dependency", "C": "combine"}[kind],
                           if_category_id=cat_ids[ic], if_value=iv, then_category_id=cat_ids[tc],
                           then_value="" if kind == "C" else tv,
                           then_values_json=json.dumps(tv) if kind == "C" else None))
    helper = _AstHelper(cat_ids, val_ids)
    for name, build in CONSTRAINTS:
        ast = build(helper)
        db.add(models.Constraint(project_id=p.id, name=name, kind=ast["kind"],
                                 expression_json=json.dumps(ast), is_valid=True))
    db.commit()
    pid = p.id
    db.close()
    return pid


def _engine(cats):
    return build_engine(cats, RULES + [("X", build) for _name, build in CONSTRAINTS])


def _generate(client, pid, **payload):
    r = client.post(f"/api/projects/{pid}/generate", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    tcs = client.get(f"/api/generations/{body['generation_id']}/testcases").json()["testcases"]
    return body, [tc["assignments"] for tc in tcs]


def _inputs(tc):
    return {c: tc[c] for c in VALID}


def _error_count(tc):
    return sum(tc[c] in errs for c, errs in ERRORS.items())


@pytest.mark.parametrize("strategy,t_strength,t", STRATEGIES)
def test_mit_regeln_kein_verbotener_testfall_und_volle_abdeckung(auth_client, project, strategy, t_strength, t):
    payload = {"strategy": strategy, "apply_rules": True, "single_error": True}
    if t_strength:
        payload["t_strength"] = t_strength
    body, cases = _generate(auth_client, project, **payload)
    full = {c: VALID[c] + ERRORS.get(c, []) for c in VALID}
    engine = _engine(full)
    inputs = [_inputs(tc) for tc in cases]
    assert inputs, body
    assert all(is_valid(engine, tc) for tc in inputs), [tc for tc in inputs if not is_valid(engine, tc)][:3]
    assert all(tc[RESULT[0]] == "" for tc in cases)
    # Fehlerwerte: hoechstens einer je Testfall, jeder geprueft
    assert all(_error_count(tc) <= 1 for tc in inputs) or strategy == "each"
    tested = {(c, tc[c]) for tc in inputs for c in ERRORS if tc[c] in ERRORS[c] and _error_count(tc) == 1}
    assert tested == {(c, v) for c, errs in ERRORS.items() for v in errs}
    # Abdeckung der Methode ueber die gueltigen Werte unter allen Regeln und Constraints
    positive = [tc for tc in inputs if _error_count(tc) == 0]
    assert not missing_tuples(VALID, _engine(VALID), positive, t), body["warnings"]
    assert len({tuple(sorted(tc.items())) for tc in inputs}) == len(inputs)


@pytest.mark.parametrize("strategy,t_strength,t", STRATEGIES)
def test_mit_regeln_ohne_einzelfehler_option(auth_client, project, strategy, t_strength, t):
    payload = {"strategy": strategy, "apply_rules": True, "single_error": False}
    if t_strength:
        payload["t_strength"] = t_strength
    _body, cases = _generate(auth_client, project, **payload)
    full = {c: VALID[c] + ERRORS.get(c, []) for c in VALID}
    engine = _engine(full)
    inputs = [_inputs(tc) for tc in cases]
    assert all(is_valid(engine, tc) for tc in inputs)
    assert not missing_tuples(full, engine, inputs, t)


def test_ohne_regeln_wird_nichts_gefiltert_und_hinweis_nennt_constraints(auth_client, project):
    body, cases = _generate(auth_client, project, strategy="all", apply_rules=False, single_error=False)
    full = {c: VALID[c] + ERRORS.get(c, []) for c in VALID}
    assert len(cases) == body["total_possible"] == 4 * 4 * 3 * 3
    engine = _engine(full)
    assert any(not is_valid(engine, _inputs(tc)) for tc in cases)
    assert "Das Projekt hat 3 Regeln und 2 Constraints, sie wurden nicht angewendet (apply_rules=false)." in body["warnings"]


def test_nur_constraints_ohne_apply_rules_werden_gemeldet(auth_client, project):
    """Bug: ohne klassische Regeln fehlte der Hinweis, dass Constraints nicht angewendet wurden."""
    db = SessionLocal()
    db.query(models.Rule).filter(models.Rule.project_id == project).delete()
    db.commit()
    db.close()
    body, _cases = _generate(auth_client, project, strategy="pairwise", apply_rules=False)
    assert "Das Projekt hat 2 Constraints, sie wurden nicht angewendet (apply_rules=false)." in body["warnings"]


@pytest.mark.parametrize("strategy", ["each", "pairwise", "linear", "mcdc", "risk_based"])
def test_ohne_regeln_volle_abdeckung_aller_werte(auth_client, project, strategy):
    body, cases = _generate(auth_client, project, strategy=strategy, apply_rules=False, single_error=False)
    full = {c: VALID[c] + ERRORS.get(c, []) for c in VALID}
    t = 2 if strategy == "pairwise" else 1
    assert not missing_tuples(full, build_engine(full, []), [_inputs(tc) for tc in cases], t)


def test_mcdc_meldet_werte_ohne_unabhaengigkeitspaar(auth_client, project):
    """Welt nur mit Spedition und Spedition nur mit Welt (zwei Abhaengigkeiten): Fuer Land=Welt
    gibt es kein Testfallpaar, das sich nur im Land unterscheidet, fuer Versand=Spedition keines,
    das sich nur im Versand unterscheidet. Beides muss als Hinweis erscheinen."""
    db = SessionLocal()
    cats = {c.name: c.id for c in db.query(models.Category).filter(models.Category.project_id == project)}
    db.add(models.Rule(project_id=project, type="dependency", if_category_id=cats["Land"], if_value="Welt",
                       then_category_id=cats["Versand"], then_value="Spedition"))
    db.add(models.Rule(project_id=project, type="dependency", if_category_id=cats["Versand"], if_value="Spedition",
                       then_category_id=cats["Land"], then_value="Welt"))
    db.commit()
    db.close()
    body, cases = _generate(auth_client, project, strategy="mcdc", apply_rules=True)
    hints = [w for w in body["warnings"] if w.startswith("MC/DC:")]
    assert any("'Welt' (Land)" in w for w in hints), body["warnings"]
    assert any("'Spedition' (Versand)" in w for w in hints), body["warnings"]


def test_widerspruechliche_constraints_liefern_keine_testfaelle(auth_client, project):
    db = SessionLocal()
    cat = db.query(models.Category).filter(models.Category.project_id == project, models.Category.name == "Land").one()
    de = db.query(models.Value).filter(models.Value.category_id == cat.id, models.Value.value == "DE").one()
    eq = {"op": "eq", "category_id": cat.id, "value_id": de.id}
    for cond, cons in ((eq, {"op": "ne", "category_id": cat.id, "value_id": de.id}),
                       ({"op": "ne", "category_id": cat.id, "value_id": de.id}, eq)):
        db.add(models.Constraint(project_id=project, name=f"W{len(str(cond))}", kind="implies", is_valid=True,
                                 expression_json=json.dumps({"kind": "implies", "condition": cond, "consequence": cons})))
    db.commit()
    db.close()
    for strategy in ("each", "pairwise", "all", "mcdc", "linear", "risk_based"):
        body, cases = _generate(auth_client, project, strategy=strategy, apply_rules=True, single_error=False)
        assert cases == [], strategy
        assert body["warnings"], strategy


@pytest.mark.parametrize("strategy", ["pairwise", "all"])
def test_limit_kuerzt_nur_und_meldet_es(auth_client, project, strategy):
    full, _ = _generate(auth_client, project, strategy=strategy, apply_rules=True)
    body, cases = _generate(auth_client, project, strategy=strategy, apply_rules=True, limit=5)
    assert len(cases) == 5 and body["truncated"] is True and full["count"] > 5
    engine = _engine({c: VALID[c] + ERRORS.get(c, []) for c in VALID})
    assert all(is_valid(engine, _inputs(tc)) for tc in cases)


@pytest.mark.parametrize("apply_rules", [True, False])
def test_mcdc_basis_wie_lineare_expansion(auth_client, project, apply_rules):
    """PO-Entscheidung: MC/DC-Basis = Default; ohne Default der gueltige Wert mit dem hoechsten
    Risiko (bei Gleichstand der erste), nie ein Fehlerwert; Hinweise wie bei der Linearen Expansion."""
    body, cases = _generate(auth_client, project, strategy="mcdc", apply_rules=apply_rules)
    assert _inputs(cases[0]) == {"Zahlart": "Karte", "Versand": "Spedition", "Gewicht": "mittel", "Land": "DE"}
    assert ("MC/DC: Ohne Default-Wert, Basis ist Zahlart = 'Karte' (hoechstes Risiko); "
            "Versand = 'Spedition' (hoechstes Risiko).") in body["warnings"], body["warnings"]
    # jede Abweichung von TF_1 betrifft genau eine Kategorie (ohne Regeln)
    if not apply_rules:
        base = _inputs(cases[0])
        for tc in cases[1:]:
            if _error_count(_inputs(tc)) == 0:  # Fehlerwert-Testfaelle haben eine eigene Vorlage
                assert sum(_inputs(tc)[c] != base[c] for c in base) == 1, tc


def test_mcdc_fehlerwert_als_default_ist_nie_basis(auth_client, project):
    db = SessionLocal()
    cat = db.query(models.Category).filter(models.Category.project_id == project,
                                           models.Category.name == "Gewicht").one()
    for v in db.query(models.Value).filter(models.Value.category_id == cat.id):
        v.is_default = v.value == "negativ"
    db.commit()
    db.close()
    body, cases = _generate(auth_client, project, strategy="mcdc", single_error=False)
    assert cases[0]["Gewicht"] == "schwer"
    assert any(w.startswith("MC/DC: Der Default-Wert 'negativ' (Gewicht) ist ein Fehlerwert") for w in body["warnings"])
