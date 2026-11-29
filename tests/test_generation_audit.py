"""Systematische Pruefung der Testfall-Generierung (alle Methoden, Regeln und Constraints).

Fuer zufaellige, reproduzierbare Projekte wird ueber die echte API generiert und mit einer
UNABHAENGIGEN Auswertung geprueft:

1. Gueltigkeit: Jeder Testfall belegt alle Kategorien mit bekannten Werten und haelt alle
   Regeln (exclude, dependency, combine) und alle Constraints (forbid, implies) ein.
2. Abdeckung: Das Ziel der Methode ist erreicht, gemessen an dem, was unter den Regeln
   ueberhaupt erreichbar ist (Brute Force ueber alle gueltigen Kombinationen):
   - all: genau alle gueltigen Kombinationen
   - each, linear, mcdc, risk_based: jeder erreichbare Wert mindestens einmal
   - pairwise / t_wise (t=2): jedes erreichbare Wertepaar; t_wise mit t=3: jedes Tripel
3. Keine doppelten Testfaelle.
"""
import itertools
import json
import random

import pytest

from app import models
from app.database import SessionLocal

STRATEGIES = [
    ("all", None), ("each", None), ("linear", None), ("pairwise", None),
    ("t_wise", 2), ("t_wise", 3), ("mcdc", None), ("risk_based", None),
]


# --------------------------------------------------------------------------- Unabhaengige Auswertung

def _eval(expr, tc_ids):
    """Zweiwertige Auswertung eines Constraint-Ausdrucks auf einer vollstaendigen Belegung {cat_id: value_id}."""
    op = expr["op"]
    if op == "and":
        return all(_eval(a, tc_ids) for a in expr["args"])
    if op == "or":
        return any(_eval(a, tc_ids) for a in expr["args"])
    if op == "not":
        return not _eval(expr["arg"], tc_ids)
    have = tc_ids[expr["category_id"]]
    if op == "eq":
        return have == expr["value_id"]
    if op == "ne":
        return have != expr["value_id"]
    if op == "in":
        return have in expr["value_ids"]
    if op == "not_in":
        return have not in expr["value_ids"]
    raise AssertionError(f"unbekannter Operator {op}")


def _violations(tc, spec):
    """Liste der verletzten Regeln/Constraints fuer einen vollstaendigen Testfall {Kategorie: Wert}."""
    out = []
    for r in spec["rules"]:
        a, b = tc[r["if_cat"]] == r["if_val"], tc[r["then_cat"]]
        if r["type"] == "exclude" and a and b == r["then_val"]:
            out.append(f"exclude {r}")
        if r["type"] == "dependency" and a and b != r["then_val"]:
            out.append(f"dependency {r}")
        if r["type"] == "combine" and a and b not in r["allowed"]:
            out.append(f"combine {r}")
    ids = {spec["cat_id"][c]: spec["val_id"][(c, v)] for c, v in tc.items()}
    for c in spec["constraints"]:
        cond = _eval(c["condition"], ids)
        if c["kind"] == "forbid" and cond:
            out.append(f"forbid {c['name']}")
        if c["kind"] == "implies" and cond and not _eval(c["consequence"], ids):
            out.append(f"implies {c['name']}")
    return out


def _valid_combinations(spec):
    cats = list(spec["values"])
    result = []
    for combo in itertools.product(*[spec["values"][c] for c in cats]):
        tc = dict(zip(cats, combo))
        if not _violations(tc, spec):
            result.append(tc)
    return result


def _tuples(tc, t):
    return {tuple(sorted((c, tc[c]) for c in cs)) for cs in itertools.combinations(sorted(tc), t)}


# --------------------------------------------------------------------------- Zufaellige Projekte

def _random_spec(rng):
    n_cats = rng.randint(3, 4)
    values = {f"K{i}": [f"k{i}w{j}" for j in range(rng.randint(2, 3))] for i in range(n_cats)}
    cats = list(values)
    rules = []
    for _ in range(rng.randint(0, 3)):
        a, b = rng.sample(cats, 2)
        typ = rng.choice(["exclude", "dependency", "combine"])
        r = {"type": typ, "if_cat": a, "if_val": rng.choice(values[a]), "then_cat": b,
             "then_val": rng.choice(values[b])}
        if typ == "combine":
            r["allowed"] = rng.sample(values[b], rng.randint(1, len(values[b]) - 1))
            r["then_val"] = r["allowed"][0]
        rules.append(r)
    constraints = []
    for k in range(rng.randint(0, 2)):
        constraints.append({"name": f"C{k}", "kind": rng.choice(["forbid", "implies"]),
                            "cond_spec": _random_expr(rng, values, cats),
                            "cons_spec": _random_expr(rng, values, cats)})
    return {"values": values, "rules": rules, "constraints_spec": constraints}


def _random_expr(rng, values, cats):
    """Ausdruck mit Namen; IDs werden nach dem Anlegen eingesetzt."""
    def leaf():
        c = rng.choice(cats)
        op = rng.choice(["eq", "ne", "in", "not_in"])
        if op in ("eq", "ne"):
            return {"op": op, "cat": c, "val": rng.choice(values[c])}
        return {"op": op, "cat": c, "vals": rng.sample(values[c], rng.randint(1, len(values[c]) - 1))}
    kind = rng.choice(["leaf", "and", "or", "not"])
    if kind == "leaf":
        return leaf()
    if kind == "not":
        return {"op": "not", "arg": leaf()}
    return {"op": kind, "args": [leaf(), leaf()]}


def _to_ids(e, spec):
    if e["op"] in ("and", "or"):
        return {"op": e["op"], "args": [_to_ids(a, spec) for a in e["args"]]}
    if e["op"] == "not":
        return {"op": "not", "arg": _to_ids(e["arg"], spec)}
    cid = spec["cat_id"][e["cat"]]
    if "val" in e:
        return {"op": e["op"], "category_id": cid, "value_id": spec["val_id"][(e["cat"], e["val"])]}
    return {"op": e["op"], "category_id": cid, "value_ids": [spec["val_id"][(e["cat"], v)] for v in e["vals"]]}


def _create(spec, name):
    db = SessionLocal()
    try:
        p = models.Project(name=name)
        db.add(p)
        db.flush()
        spec["pid"] = p.id
        spec["cat_id"], spec["val_id"] = {}, {}
        for ci, (cname, vals) in enumerate(spec["values"].items()):
            c = models.Category(project_id=p.id, name=cname, order_index=ci)
            db.add(c)
            db.flush()
            spec["cat_id"][cname] = c.id
            for vi, v in enumerate(vals):
                val = models.Value(category_id=c.id, value=v, order_index=vi, risk_weight=1 + vi)
                db.add(val)
                db.flush()
                spec["val_id"][(cname, v)] = val.id
        for r in spec["rules"]:
            db.add(models.Rule(project_id=p.id, type=r["type"],
                               if_category_id=spec["cat_id"][r["if_cat"]], if_value=r["if_val"],
                               then_category_id=spec["cat_id"][r["then_cat"]], then_value=r["then_val"],
                               then_values_json=json.dumps(r["allowed"]) if r["type"] == "combine" else None))
        spec["constraints"] = []
        for c in spec["constraints_spec"]:
            ast = {"kind": c["kind"], "condition": _to_ids(c["cond_spec"], spec)}
            if c["kind"] == "implies":
                ast["consequence"] = _to_ids(c["cons_spec"], spec)
            db.add(models.Constraint(project_id=p.id, name=c["name"], kind=c["kind"],
                                     expression_json=json.dumps(ast)))
            spec["constraints"].append({"name": c["name"], **ast})
        db.commit()
    finally:
        db.close()


# --------------------------------------------------------------------------- Pruefung

def _audit(client, spec, strategy, t):
    body = {"strategy": strategy, "apply_rules": True}
    if t:
        body["t_strength"] = t
    r = client.post(f"/api/projects/{spec['pid']}/generate", json=body)
    assert r.status_code == 200, r.text
    gid = r.json()["generation_id"]
    cases = [tc["assignments"] for tc in client.get(f"/api/generations/{gid}/testcases").json()["testcases"]]
    valid = _valid_combinations(spec)
    problems = []
    for tc in cases:
        if set(tc) != set(spec["values"]) or any(tc[c] not in spec["values"][c] for c in tc):
            problems.append(f"unvollstaendig/unbekannt: {tc}")
        elif _violations(tc, spec):
            problems.append(f"verletzt {_violations(tc, spec)}: {tc}")
    keys = [tuple(sorted(tc.items())) for tc in cases]
    if len(keys) != len(set(keys)):
        problems.append(f"doppelte Testfaelle: {len(keys) - len(set(keys))}")
    if strategy == "all":
        missing = {tuple(sorted(v.items())) for v in valid} - set(keys)
        if missing:
            problems.append(f"fehlende Kombinationen: {sorted(missing)[:3]}")
    else:
        strength = {"pairwise": 2, "t_wise": t}.get(strategy, 1)
        strength = min(strength, len(spec["values"]))
        reachable = set().union(*[_tuples(v, strength) for v in valid]) if valid else set()
        covered = set().union(*[_tuples(tc, strength) for tc in cases]) if cases else set()
        missing = reachable - covered
        if missing:
            problems.append(f"nicht abgedeckt (t={strength}): {sorted(missing)[:3]} von {len(missing)}")
    return problems


SEEDS = list(range(30))


@pytest.mark.parametrize("seed", SEEDS)
def test_generation_is_valid_and_complete(auth_client, seed):
    rng = random.Random(seed)
    spec = _random_spec(rng)
    _create(spec, f"Audit {seed}")
    report = {}
    for strategy, t in STRATEGIES:
        problems = _audit(auth_client, spec, strategy, t)
        if problems:
            report[f"{strategy}{'' if t is None else t}"] = problems
    assert not report, json.dumps({"spec": {k: spec[k] for k in ("values", "rules", "constraints_spec")},
                                   "befunde": report}, ensure_ascii=False, indent=1)
