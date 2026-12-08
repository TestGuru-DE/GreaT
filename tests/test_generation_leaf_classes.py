"""Hierarchische Klassen: kombiniert werden nur Blattklassen (Klassifikationsbaummethode).

PO-Entscheidung: Hat ein Wert Unterklassen, wird er nicht selbst kombiniert, nur seine
Blattklassen, bei allen Methoden. Ein Oberwert steht fuer "irgendeine seiner Blattklassen":
- Default auf einem Oberwert -> gueltige Blattklasse mit dem hoechsten Risiko (Hinweis),
- Fehlerwert vererbt sich auf die Blattklassen,
- Regeln und Constraints mit Oberwerten gelten fuer seine Blattklassen.

Modell (Gewicht mit zwei Ebenen):
    bis 20 kg (Default)        -> bis 5 kg -> bis 1 kg (Risiko 4), 1 bis 5 kg (Risiko 1)
                               -> 5 bis 20 kg (Risiko 3)
    ueber 20 kg
    ungueltig (Fehlerwert)     -> negativ, Text
"""
import json

import pytest

from app import models
from app.database import SessionLocal
from combinatorics_oracle import _AstHelper, build_engine, is_valid, missing_tuples

TREE = [  # (Wert, Oberwert, Risiko, gueltig, Default)
    ("bis 20 kg", None, 1, True, True),
    ("bis 5 kg", "bis 20 kg", 2, True, False),
    ("bis 1 kg", "bis 5 kg", 4, True, False),
    ("1 bis 5 kg", "bis 5 kg", 1, True, False),
    ("5 bis 20 kg", "bis 20 kg", 3, True, False),
    ("ueber 20 kg", None, 1, True, False),
    ("ungueltig", None, 1, False, False),
    ("negativ", "ungueltig", 1, True, False),
    ("Text", "ungueltig", 1, True, False),
]
PARENTS = {"bis 20 kg", "bis 5 kg", "ungueltig"}
LEAVES_VALID = ["bis 1 kg", "1 bis 5 kg", "5 bis 20 kg", "ueber 20 kg"]
LEAVES_ERROR = ["negativ", "Text"]
OTHER = {"Versand": ["Standard", "Express", "Spedition"], "Land": ["DE", "EU"]}
VALID = {"Gewicht": LEAVES_VALID, **OTHER}

# Regeln auf Oberwerten ...
RULES = [
    ("exclude", "Versand", "Spedition", "Gewicht", "bis 20 kg"),
    ("dependency", "Land", "EU", "Gewicht", "bis 5 kg"),
    ("combine", "Versand", "Express", "Gewicht", ["bis 5 kg", "ueber 20 kg"]),
]
CONSTRAINT = lambda h: {"kind": "implies", "condition": h.eq("Versand", "Standard"),  # noqa: E731
                        "consequence": h.isin("Gewicht", ["bis 20 kg"])}
# ... und ihre Bedeutung auf Blattklassen (Orakel)
EXPECTED = (
    [("F", "Versand", "Spedition", "Gewicht", v) for v in ["bis 1 kg", "1 bis 5 kg", "5 bis 20 kg"]]
    + [("C", "Land", "EU", "Gewicht", ["bis 1 kg", "1 bis 5 kg"]),
       ("C", "Versand", "Express", "Gewicht", ["bis 1 kg", "1 bis 5 kg", "ueber 20 kg"]),
       ("X", lambda h: {"kind": "implies", "condition": h.eq("Versand", "Standard"),
                        "consequence": h.isin("Gewicht", ["bis 1 kg", "1 bis 5 kg", "5 bis 20 kg"])})]
)

STRATEGIES = [("each", None, 1), ("pairwise", None, 2), ("t_wise", 3, 3), ("all", None, 99),
              ("mcdc", None, 1), ("risk_based", None, 1), ("linear", None, 1)]


def _project(with_rules: bool):
    db = SessionLocal()
    p = models.Project(name="Blattklassen")
    db.add(p)
    db.flush()
    cat_ids, val_ids = {}, {}
    g = models.Category(project_id=p.id, name="Gewicht", order_index=0)
    db.add(g)
    db.flush()
    cat_ids["Gewicht"] = g.id
    ids = {}
    for i, (value, parent, risk, allowed, default) in enumerate(TREE):
        v = models.Value(category_id=g.id, value=value, order_index=i, risk_weight=risk, allowed=allowed,
                         is_default=default, parent_value_id=ids.get(parent))
        db.add(v)
        db.flush()
        ids[value] = v.id
        val_ids[(g.id, value)] = v.id
    for k, (cat, vals) in enumerate(OTHER.items(), start=1):
        c = models.Category(project_id=p.id, name=cat, order_index=k)
        db.add(c)
        db.flush()
        cat_ids[cat] = c.id
        for j, value in enumerate(vals):
            v = models.Value(category_id=c.id, value=value, order_index=j, is_default=(value == "DE"))
            db.add(v)
            db.flush()
            val_ids[(c.id, value)] = v.id
    if with_rules:
        for kind, ic, iv, tc, tv in RULES:
            db.add(models.Rule(project_id=p.id, type=kind, if_category_id=cat_ids[ic], if_value=iv,
                               then_category_id=cat_ids[tc], then_value="" if kind == "combine" else tv,
                               then_values_json=json.dumps(tv) if kind == "combine" else None))
        ast = CONSTRAINT(_AstHelper(cat_ids, val_ids))
        db.add(models.Constraint(project_id=p.id, name="Standard bis 20 kg", kind="implies",
                                 expression_json=json.dumps(ast), is_valid=True))
    db.commit()
    pid = p.id
    db.close()
    return pid


@pytest.fixture
def project():
    return _project(with_rules=True)


@pytest.fixture
def plain_project():
    return _project(with_rules=False)


def _generate(client, pid, **payload):
    r = client.post(f"/api/projects/{pid}/generate", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    tcs = client.get(f"/api/generations/{body['generation_id']}/testcases").json()["testcases"]
    return body, [tc["assignments"] for tc in tcs]


@pytest.mark.parametrize("strategy,t_strength,t", STRATEGIES)
def test_nur_blattklassen_werden_kombiniert(auth_client, plain_project, strategy, t_strength, t):
    payload = {"strategy": strategy, "single_error": True}
    if t_strength:
        payload["t_strength"] = t_strength
    _body, cases = _generate(auth_client, plain_project, **payload)
    assert not any(tc["Gewicht"] in PARENTS for tc in cases)
    assert {tc["Gewicht"] for tc in cases} == set(LEAVES_VALID + LEAVES_ERROR)
    positive = [tc for tc in cases if tc["Gewicht"] not in LEAVES_ERROR]
    assert not missing_tuples(VALID, build_engine(VALID, []), positive, t)


@pytest.mark.parametrize("strategy,t_strength,t", STRATEGIES)
def test_regeln_und_constraints_auf_oberwerten_gelten_fuer_die_blattklassen(auth_client, project, strategy,
                                                                          t_strength, t):
    payload = {"strategy": strategy, "apply_rules": True, "single_error": True}
    if t_strength:
        payload["t_strength"] = t_strength
    body, cases = _generate(auth_client, project, **payload)
    full = {"Gewicht": LEAVES_VALID + LEAVES_ERROR, **OTHER}
    engine = build_engine(full, EXPECTED)
    assert cases and all(is_valid(engine, tc) for tc in cases), [tc for tc in cases if not is_valid(engine, tc)][:3]
    assert not any(tc["Gewicht"] in PARENTS for tc in cases)
    positive = [tc for tc in cases if tc["Gewicht"] not in LEAVES_ERROR]
    assert not missing_tuples(VALID, build_engine(VALID, EXPECTED), positive, t), body["warnings"]


@pytest.mark.parametrize("strategy", ["pairwise", "all", "linear", "mcdc", "each"])
def test_fehlerwert_vererbt_sich_auf_die_blattklassen(auth_client, plain_project, strategy):
    _body, cases = _generate(auth_client, plain_project, strategy=strategy, single_error=True)
    errors = [tc for tc in cases if tc["Gewicht"] in LEAVES_ERROR]
    assert {tc["Gewicht"] for tc in errors} == set(LEAVES_ERROR)
    # Fehlerwert-Testfaelle stehen am Ende
    flags = [tc["Gewicht"] in LEAVES_ERROR for tc in cases]
    assert flags == sorted(flags)


@pytest.mark.parametrize("strategy", ["linear", "mcdc"])
def test_default_auf_oberwert_ist_die_riskanteste_gueltige_blattklasse(auth_client, plain_project, strategy):
    body, cases = _generate(auth_client, plain_project, strategy=strategy)
    assert cases[0]["Gewicht"] == "bis 1 kg"
    assert any("Default 'bis 20 kg' (Gewicht) hat Unterklassen" in w and "'bis 1 kg'" in w
               for w in body["warnings"]), body["warnings"]


def test_risikobasiert_nutzt_das_gewicht_der_blattklasse(auth_client, plain_project):
    _body, cases = _generate(auth_client, plain_project, strategy="risk_based", testcase_count=12, single_error=False)
    counts = {v: sum(tc["Gewicht"] == v for tc in cases) for v in LEAVES_VALID}
    assert counts["bis 1 kg"] > counts["1 bis 5 kg"]


def test_manuelle_pruefung_wendet_regel_auf_oberwert_an(auth_client, project):
    r = auth_client.post(f"/api/projects/{project}/testcases/check",
                         json={"assignment": {"Versand": "Spedition", "Gewicht": "bis 1 kg", "Land": "DE"}})
    assert r.status_code == 200, r.text
    assert any("Spedition" in v for v in r.json()["violations"])
    r = auth_client.post(f"/api/projects/{project}/testcases/check",
                         json={"assignment": {"Versand": "Express", "Gewicht": "5 bis 20 kg", "Land": "DE"}})
    assert not r.json()["valid"]
    r = auth_client.post(f"/api/projects/{project}/testcases/check",
                         json={"assignment": {"Versand": "Express", "Gewicht": "1 bis 5 kg", "Land": "EU"}})
    assert r.json()["valid"], r.json()


def test_ohne_hierarchie_unveraendert(auth_client):
    """Projekte ohne Unterklassen: dieselben Werte wie bisher (Oberwert-Logik greift nicht)."""
    db = SessionLocal()
    p = models.Project(name="Flach")
    db.add(p)
    db.flush()
    c = models.Category(project_id=p.id, name="A", order_index=0)
    db.add(c)
    db.flush()
    for j, v in enumerate(["a1", "a2"]):
        db.add(models.Value(category_id=c.id, value=v, order_index=j))
    db.commit()
    pid = p.id
    db.close()
    _body, cases = _generate(auth_client, pid, strategy="all")
    assert sorted(tc["A"] for tc in cases) == ["a1", "a2"]


def _tree_project(spec):
    """spec: [(Wert, Oberwert, Risiko)] in einer Kategorie "K"; dazu Kategorie "L" mit l1, l2."""
    db = SessionLocal()
    p = models.Project(name="Risiko-Vererbung")
    db.add(p)
    db.flush()
    k = models.Category(project_id=p.id, name="K", order_index=0)
    l = models.Category(project_id=p.id, name="L", order_index=1)
    db.add_all([k, l])
    db.flush()
    ids = {}
    for i, (value, parent, risk) in enumerate(spec):
        v = models.Value(category_id=k.id, value=value, order_index=i, risk_weight=risk, parent_value_id=ids.get(parent))
        db.add(v)
        db.flush()
        ids[value] = v.id
    for j, value in enumerate(["l1", "l2"]):
        db.add(models.Value(category_id=l.id, value=value, order_index=j))
    db.commit()
    pid = p.id
    db.close()
    return pid, ids


@pytest.mark.parametrize("spec,leaf,expected", [
    ([("O", None, 5), ("B", "O", 1)], "B", 5),                       # Oberwert 5, Blattklasse 1 -> 5
    ([("O", None, 5), ("B", "O", 7)], "B", 7),                       # Blattklasse 7, Oberwert 5 -> 7
    ([("G", None, 9), ("O", "G", 2), ("B", "O", 3)], "B", 9),        # ueber alle Ebenen
    ([("G", None, 1), ("O", "G", 6), ("B", "O", 3)], "B", 6),
    ([("X", None, 4)], "X", 4),                                      # ohne Oberwert unveraendert
])
def test_blattklasse_erbt_das_hoehere_risiko_der_oberwerte(spec, leaf, expected):
    from app.hierarchy import ValueTree
    from app.services import load_categories_values_weighted, load_risk_model
    pid, ids = _tree_project(spec)
    db = SessionLocal()
    try:
        assert ValueTree(db, pid).risk(ids[leaf]) == expected
        assert dict(load_categories_values_weighted(db, pid)["K"]) == {leaf: expected}
        weighted, _ = load_risk_model(db, pid)
        assert dict(weighted["K"]) == {leaf: expected}
    finally:
        db.close()


def test_risikoverteilung_und_default_nutzen_das_geerbte_risiko(auth_client):
    # O (5) mit Blattklassen a (1) und b (3): wirksam a=5, b=5 -> Gleichstand, erste; c ohne Oberwert 2
    pid, _ids = _tree_project([("O", None, 5), ("a", "O", 1), ("b", "O", 3), ("c", None, 2)])
    r = auth_client.get(f"/api/projects/{pid}/risk-distribution")
    assert r.status_code == 200, r.text
    weights = {v["value"]: v["weight"] for v in r.json()["values"] if v["category"] == "K"}
    assert weights == {"a": 5, "b": 5, "c": 2}
    body, cases = _generate(auth_client, pid, strategy="linear")
    assert cases[0]["K"] == "a"  # ohne Default: hoechstes (geerbtes) Risiko, bei Gleichstand der erste
