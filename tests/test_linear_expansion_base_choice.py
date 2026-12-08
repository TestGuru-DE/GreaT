"""Lineare Expansion nach Base Choice: TF_1 ist der Default-Testfall.

Regression: Die Risiko-Sortierung (REQ-3034) lief auch ueber die Lineare Expansion und schob den
Basistestfall nach hinten; TF_1 war der Testfall mit dem hoechsten kumulierten Risiko
(z. B. "Paeckchen" im Beispielprojekt Portoberechnung).

Regeln (Base Choice nach Ammann/Offutt, Lineare Expansion der Klassifikationsbaummethode):
- TF_1 ist der Basistestfall aus den Default-Werten.
- Jeder weitere Testfall weicht in genau einer Kategorie vom Basistestfall ab.
- Ohne Default gilt der erste gueltige Wert; Fehlerwerte sind nie Basis.
- Verbieten Regeln die Default-Kombination, ist TF_1 der naechstgelegene gueltige Basistestfall
  (mit Hinweis).
"""
from pathlib import Path

import pytest

from app import models
from app.database import SessionLocal
from app.services import keep_base_first, linear_base_values, linear_categories
from combinatorics import linear_expansion
from core.rules.rule_engine import ForbiddenRule, RuleEngine

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "portoberechnung.great.yaml"
PORTO_INPUTS = ["Gewicht", "Größe", "Transportart", "Zielland"]
PORTO_DEFAULTS = {"Gewicht": "1kg–2kg", "Größe": "Großbrief", "Transportart": "Express", "Zielland": "Deutschland"}


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def _make_project(name, spec, defaults=None, errors=None, weights=None):
    """spec: {Kategorie: [Werte]}; errors: {Kategorie: [Fehlerwerte]}; weights: {(Kat, Wert): Gewicht}."""
    defaults, errors, weights = defaults or {}, errors or {}, weights or {}
    db = SessionLocal()
    try:
        p = models.Project(name=name)
        db.add(p)
        db.flush()
        for ci, (cname, vals) in enumerate(spec.items()):
            c = models.Category(project_id=p.id, name=cname, order_index=ci)
            db.add(c)
            db.flush()
            for vi, v in enumerate(vals):
                db.add(models.Value(
                    category_id=c.id, value=v, order_index=vi,
                    is_default=defaults.get(cname) == v,
                    allowed=v not in errors.get(cname, []),
                    risk_weight=weights.get((cname, v), 1),
                ))
        db.commit()
        return p.id
    finally:
        db.close()


def _import_porto(name):
    """Beispielprojekt Portoberechnung als eigenes Projekt (unter anderem Namen) importieren."""
    import yaml
    from app import model_io

    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["projectName"] = name
    db = SessionLocal()
    try:
        project = model_io.apply_model(db, None, yaml.safe_dump(data, allow_unicode=True), "yaml")
        db.commit()
        return project.id
    finally:
        db.close()


def _set_defaults(pid, defaults):
    db = SessionLocal()
    try:
        for cname, value in defaults.items():
            cat = db.query(models.Category).filter_by(project_id=pid, name=cname).one()
            for v in db.query(models.Value).filter_by(category_id=cat.id):
                v.is_default = v.value == value
        db.commit()
    finally:
        db.close()


def _set_weight(pid, cname, value, weight):
    db = SessionLocal()
    try:
        cat = db.query(models.Category).filter_by(project_id=pid, name=cname).one()
        db.query(models.Value).filter_by(category_id=cat.id, value=value).one().risk_weight = weight
        db.commit()
    finally:
        db.close()


def _add_exclude(pid, if_cat, if_val, then_cat, then_val):
    db = SessionLocal()
    try:
        ids = {c.name: c.id for c in db.query(models.Category).filter_by(project_id=pid)}
        db.add(models.Rule(project_id=pid, type="exclude", if_category_id=ids[if_cat], if_value=if_val,
                           then_category_id=ids[then_cat], then_value=then_val))
        db.commit()
    finally:
        db.close()


def _generate(client, pid, **payload):
    r = client.post(f"/api/projects/{pid}/generate", json={"strategy": "linear", **payload})
    assert r.status_code == 200, r.text
    body = r.json()
    tcs = client.get(f"/api/generations/{body['generation_id']}/testcases").json()["testcases"]
    return body, [tc["assignments"] for tc in tcs]


def _only(tc, keys):
    return {k: tc[k] for k in keys}


def _deviations(tc, base):
    return [k for k in base if tc[k] != base[k]]


def _assert_base_choice(cases, base, spec):
    """TF_1 == Basis, jeder weitere Testfall weicht in genau einer Kategorie ab, alle Werte abgedeckt."""
    keys = list(base)
    assert _only(cases[0], keys) == base
    for tc in cases[1:]:
        assert len(_deviations(tc, base)) == 1, tc
    assert len(cases) == 1 + sum(len(v) - 1 for v in spec.values())
    for cname, vals in spec.items():
        assert {tc[cname] for tc in cases} == set(vals)


# ---------------------------------------------------------------------------
# Beispielprojekt Portoberechnung (Fehlerbild aus der Praxis)
# ---------------------------------------------------------------------------

@pytest.fixture
def porto(admin_client):
    pid = _import_porto("Porto Base Choice")
    _set_defaults(pid, PORTO_DEFAULTS)
    return pid


def _porto_spec(client, pid):
    from app.services import load_categories_values
    db = SessionLocal()
    try:
        return {k: v for k, v in load_categories_values(db, pid).items() if k in PORTO_INPUTS}
    finally:
        db.close()


def test_porto_first_testcase_is_default_combination(admin_client, porto):
    body, cases = _generate(admin_client, porto)
    assert _only(cases[0], PORTO_INPUTS) == PORTO_DEFAULTS
    assert cases[0]["Größe"] != "Päckchen"
    _assert_base_choice(cases, PORTO_DEFAULTS, _porto_spec(admin_client, porto))
    assert not any("Lineare Expansion" in w for w in body.get("warnings", []))


def test_porto_result_category_is_not_varied(admin_client, porto):
    """Die Ergebnis-Kategorie Portopreis wird nicht kombiniert und zaehlt nicht als Abweichung."""
    _, cases = _generate(admin_client, porto)
    assert len(cases) == 1 + 3 + 3 + 2 + 2
    for tc in cases[1:]:
        assert len(_deviations(tc, PORTO_DEFAULTS)) == 1


def test_porto_with_rules_applied_keeps_default_first(admin_client, porto):
    _, cases = _generate(admin_client, porto, apply_rules=True)
    assert _only(cases[0], PORTO_INPUTS) == PORTO_DEFAULTS


def test_porto_high_risk_weight_on_other_value_does_not_replace_base(admin_client, porto):
    _set_weight(porto, "Größe", "Päckchen", 10)
    _, cases = _generate(admin_client, porto)
    assert _only(cases[0], PORTO_INPUTS) == PORTO_DEFAULTS
    # Die Abweichungen bleiben nach Risiko sortiert (REQ-3034): Paeckchen kommt direkt nach der Basis
    assert cases[1]["Größe"] == "Päckchen"


def test_porto_default_combination_forbidden_by_rule(admin_client, porto):
    _add_exclude(porto, "Größe", "Großbrief", "Transportart", "Express")
    body, cases = _generate(admin_client, porto, apply_rules=True)
    first = _only(cases[0], PORTO_INPUTS)
    assert not (first["Größe"] == "Großbrief" and first["Transportart"] == "Express")
    # Naechstgelegene gueltige Basis: genau eine Abweichung von der Default-Kombination
    assert len(_deviations(first, PORTO_DEFAULTS)) == 1
    assert any("Default-Kombination ist durch Regeln ausgeschlossen" in w for w in body["warnings"])
    # Alle Werte bleiben abgedeckt
    for cname, vals in _porto_spec(admin_client, porto).items():
        assert {tc[cname] for tc in cases} == set(vals)


# ---------------------------------------------------------------------------
# Eigene Modelle: mit/ohne Default, Risiko, Fehlerwerte, Regeln
# ---------------------------------------------------------------------------

SPEC = {"Zahlung": ["Rechnung", "Karte", "PayPal"], "Versand": ["Post", "DHL"], "Land": ["DE", "AT", "CH"]}


def test_api_without_any_default_uses_first_values_and_warns(admin_client):
    pid = _make_project("LinBC ohne Default", SPEC)
    body, cases = _generate(admin_client, pid)
    _assert_base_choice(cases, {"Zahlung": "Rechnung", "Versand": "Post", "Land": "DE"}, SPEC)
    warn = [w for w in body["warnings"] if "Ohne Default-Wert" in w]
    assert warn and all(c in warn[0] for c in SPEC)


def test_api_partial_defaults(admin_client):
    pid = _make_project("LinBC teilweise Default", SPEC, defaults={"Zahlung": "PayPal", "Land": "CH"})
    body, cases = _generate(admin_client, pid)
    _assert_base_choice(cases, {"Zahlung": "PayPal", "Versand": "Post", "Land": "CH"}, SPEC)
    warn = [w for w in body["warnings"] if "Ohne Default-Wert" in w]
    assert warn and "Versand" in warn[0] and "Zahlung" not in warn[0]


def test_api_risk_weights_rank_other_value_highest(admin_client):
    defaults = {"Zahlung": "Rechnung", "Versand": "Post", "Land": "DE"}
    weights = {("Land", "CH"): 9, ("Zahlung", "Karte"): 5, ("Versand", "DHL"): 7}
    pid = _make_project("LinBC Risiko", SPEC, defaults=defaults, weights=weights)
    _, cases = _generate(admin_client, pid)
    _assert_base_choice(cases, defaults, SPEC)
    # Abweichungen nach Risiko absteigend
    assert [cases[1]["Land"], cases[2]["Versand"], cases[3]["Zahlung"]] == ["CH", "DHL", "Karte"]


@pytest.mark.parametrize("single_error", [True, False])
def test_api_error_values_never_in_base(admin_client, single_error):
    spec = {"Zahlung": ["Abgelaufen", "Rechnung", "Karte"], "Menge": ["1", "10", "-1"]}
    errors = {"Zahlung": ["Abgelaufen"], "Menge": ["-1"]}
    pid = _make_project(f"LinBC Fehler {single_error}", spec, defaults={"Menge": "10"}, errors=errors)
    body, cases = _generate(admin_client, pid, single_error=single_error)
    base = {"Zahlung": "Rechnung", "Menge": "10"}
    _assert_base_choice(cases, base, spec)
    # Fehlerwerte je einzeln, am Ende
    err = [tc for tc in cases if tc["Zahlung"] == "Abgelaufen" or tc["Menge"] == "-1"]
    assert len(err) == 2 and cases[-2:] == err


def test_api_default_marked_on_error_value_is_ignored(admin_client):
    spec = {"Zahlung": ["Rechnung", "Abgelaufen"], "Menge": ["1", "10"]}
    pid = _make_project("LinBC Default Fehlerwert", spec, defaults={"Zahlung": "Abgelaufen", "Menge": "1"},
                        errors={"Zahlung": ["Abgelaufen"]})
    body, cases = _generate(admin_client, pid)
    assert cases[0] == {**cases[0], "Zahlung": "Rechnung", "Menge": "1"}
    assert any("ist ein Fehlerwert" in w for w in body["warnings"])


def test_api_rule_forbids_default_combination(admin_client):
    defaults = {"Zahlung": "Karte", "Versand": "DHL", "Land": "AT"}
    pid = _make_project("LinBC Regel", SPEC, defaults=defaults)
    _add_exclude(pid, "Zahlung", "Karte", "Land", "AT")
    body, cases = _generate(admin_client, pid, apply_rules=True)
    first = cases[0]
    assert not (first["Zahlung"] == "Karte" and first["Land"] == "AT")
    assert len(_deviations(first, defaults)) == 1
    assert any("TF_1" in w for w in body["warnings"])
    for tc in cases:
        assert not (tc["Zahlung"] == "Karte" and tc["Land"] == "AT")
    for cname, vals in SPEC.items():
        assert {tc[cname] for tc in cases} == set(vals)


def test_api_rule_without_effect_on_base_keeps_exact_base_choice(admin_client):
    defaults = {"Zahlung": "Rechnung", "Versand": "Post", "Land": "DE"}
    pid = _make_project("LinBC Regel ohne Basis", SPEC, defaults=defaults)
    _add_exclude(pid, "Zahlung", "Karte", "Land", "CH")  # betrifft keine Base-Choice-Variante
    body, cases = _generate(admin_client, pid, apply_rules=True)
    _assert_base_choice(cases, defaults, SPEC)
    assert not any("TF_1" in w for w in body["warnings"])


# ---------------------------------------------------------------------------
# Einheitentests
# ---------------------------------------------------------------------------

def test_linear_base_values_rules():
    cats = {"A": ["x", "a1", "a2"], "B": ["b1", "b2"], "C": ["e1", "e2"]}
    errors = {"A": ["x"], "C": ["e1", "e2"]}
    # A: kein Default -> erster gueltiger; B: Default; C: nur Fehlerwerte -> erster Wert
    assert linear_base_values(cats, {"B": "b2"}, errors) == {"A": "a1", "B": "b2", "C": "e1"}
    # Default auf Fehlerwert wird ignoriert
    assert linear_base_values(cats, {"A": "x"}, errors)["A"] == "a1"
    assert linear_categories(cats, {"B": "b2"}, errors)["B"] == ["b2", "b1"]


def test_keep_base_first():
    base = {"A": "1"}
    assert keep_base_first([{"A": "2"}, base, {"A": "3"}], base) == [base, {"A": "2"}, {"A": "3"}]
    assert keep_base_first([{"A": "2"}], None) == [{"A": "2"}]
    assert keep_base_first([{"A": "2"}], base) == [{"A": "2"}]


def test_generator_supplement_stays_close_to_base():
    """Ist eine Variante verboten, wird ein Ersatz gesucht, der moeglichst wenig vom Basistestfall abweicht."""
    cats = {"A": ["a1", "a2"], "B": ["b1", "b2", "b3"], "C": ["c1", "c2", "c3"], "D": ["d1", "d2"]}
    engine = RuleEngine([ForbiddenRule(if_category="A", if_value="a2", then_category="B", then_value="b1")])
    cases = linear_expansion.generate(cats, rule_engine=engine)
    base = {"A": "a1", "B": "b1", "C": "c1", "D": "d1"}
    assert cases[0] == base
    a2 = [tc for tc in cases if tc["A"] == "a2"]
    assert len(a2) == 1 and len(_deviations(a2[0], base)) == 2  # A und zwingend B, sonst nichts


# ---------------------------------------------------------------------------
# Ohne Default: Basis ist der gueltige Wert mit dem hoechsten Risiko (PO-Entscheidung)
# ---------------------------------------------------------------------------

def test_api_without_default_uses_highest_risk_value(admin_client):
    weights = {("Zahlung", "PayPal"): 5, ("Zahlung", "Karte"): 3, ("Land", "AT"): 4}
    pid = _make_project("LinBC hoechstes Risiko", SPEC, defaults={"Versand": "DHL"}, weights=weights)
    body, cases = _generate(admin_client, pid)
    _assert_base_choice(cases, {"Zahlung": "PayPal", "Versand": "DHL", "Land": "AT"}, SPEC)
    warn = [w for w in body["warnings"] if "Ohne Default-Wert" in w]
    assert warn and "Zahlung = 'PayPal' (hoechstes Risiko)" in warn[0] and "Land = 'AT' (hoechstes Risiko)" in warn[0]
    assert "Versand" not in warn[0]


def test_api_without_default_equal_risk_uses_first_valid_value(admin_client):
    spec = {"Zahlung": ["Abgelaufen", "Rechnung", "Karte"], "Menge": ["1", "10"]}
    weights = {("Zahlung", "Abgelaufen"): 2, ("Zahlung", "Rechnung"): 2, ("Zahlung", "Karte"): 2}
    pid = _make_project("LinBC gleiches Risiko", spec, defaults={"Menge": "10"}, weights=weights,
                        errors={"Zahlung": ["Abgelaufen"]})
    body, cases = _generate(admin_client, pid)
    _assert_base_choice(cases, {"Zahlung": "Rechnung", "Menge": "10"}, spec)
    warn = [w for w in body["warnings"] if "Ohne Default-Wert" in w]
    assert warn and "Zahlung = 'Rechnung' (erster gueltiger Wert" in warn[0]


def test_api_error_value_with_highest_risk_is_not_base(admin_client):
    spec = {"Zahlung": ["Rechnung", "Karte", "Abgelaufen"], "Menge": ["1", "10"]}
    weights = {("Zahlung", "Abgelaufen"): 9, ("Zahlung", "Karte"): 3}
    pid = _make_project("LinBC Fehlerwert hoechstes Risiko", spec, defaults={"Menge": "1"}, weights=weights,
                        errors={"Zahlung": ["Abgelaufen"]})
    body, cases = _generate(admin_client, pid)
    _assert_base_choice(cases, {"Zahlung": "Karte", "Menge": "1"}, spec)
    assert cases[-1]["Zahlung"] == "Abgelaufen"


def test_porto_without_defaults_uses_highest_risk_values(admin_client):
    pid = _import_porto("Porto ohne Defaults")
    body, cases = _generate(admin_client, pid)
    expected = {"Gewicht": "über 2kg", "Größe": "Paket", "Transportart": "Overnight", "Zielland": "Weltweit"}
    _assert_base_choice(cases, expected, _porto_spec(admin_client, pid))


def test_linear_base_values_by_risk():
    cats = {"A": ["a1", "a2", "a3"], "B": ["b1", "b2"], "C": ["x", "c1", "c2"]}
    errors = {"C": ["x"]}
    w = {"A": {"a1": 1, "a2": 3, "a3": 3}, "B": {"b1": 2, "b2": 2}, "C": {"c1": 1, "c2": 1}}
    # A: hoechstes Risiko (Gleichstand an der Spitze -> erster davon); B/C: gleiches Risiko -> erster gueltiger
    assert linear_base_values(cats, {}, errors, w) == {"A": "a2", "B": "b1", "C": "c1"}
    # Ein Default geht immer vor
    assert linear_base_values(cats, {"A": "a1"}, errors, w)["A"] == "a1"
