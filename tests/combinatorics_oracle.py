"""Pruef-Orakel fuer die Kombinatorik-Regressionstests.

Unabhaengig von den Generatoren wird hier berechnet, was eine Methode fachlich
liefern MUSS:

- gueltig: kein Testfall verletzt eine Regel oder einen Constraint
  (Verboten, Abhaengig als Bedingung, Kombinieren, logische Constraints);
- Abdeckung: jedes t-Tupel, das in IRGENDEINEM gueltigen vollstaendigen Testfall
  vorkommen kann, kommt in der Testmenge vor (NIST ACTS / PICT: Abdeckungsziel
  sind alle gueltigen t-Tupel; unmoegliche Tupel werden nicht gefordert);
- MC/DC: zu jedem Wert gibt es ein Testfallpaar, das sich nur in dieser
  Kategorie unterscheidet, sofern die Regeln ein solches Paar ueberhaupt zulassen.

Die Menge der gueltigen Testfaelle wird per Brute Force bestimmt; die Modelle
sind dafuer klein genug. Damit pruefen die Tests gegen die Definition, nicht
gegen den Algorithmus.
"""
from __future__ import annotations

import itertools
from typing import Callable, Dict, List, Tuple

from core.rules.rule_engine import CombineRule, ConstraintRule, DependencyRule, ForbiddenRule, RuleEngine

Cats = Dict[str, List[str]]
Testfall = Dict[str, str]


# ---------------------------------------------------------------------------
# Modelle: Grenzfaelle und komplexe Modelle
# ---------------------------------------------------------------------------

MODELS: Dict[str, Cats] = {
    "eine_kategorie": {"A": ["a1", "a2", "a3"]},
    "ein_wert_je_kategorie": {"A": ["a1"], "B": ["b1"], "C": ["c1", "c2"]},
    "gleich_3x3": {"A": ["a1", "a2", "a3"], "B": ["b1", "b2", "b3"], "C": ["c1", "c2", "c3"]},
    "ungleich": {"A": ["a1", "a2", "a3", "a4", "a5", "a6"], "B": ["b1", "b2"], "C": ["c1"],
                 "D": ["d1", "d2", "d3"], "E": ["e1", "e2"]},
    "bool6": {f"K{i}": ["T", "F"] for i in range(6)},
    "viele_werte": {f"P{i}": [f"p{i}_{j}" for j in range(4)] for i in range(5)},
}


# ---------------------------------------------------------------------------
# Regel- und Constraint-Varianten
# ---------------------------------------------------------------------------
# Jede Variante ist eine Liste von Eintraegen:
#   ("F", if_cat, if_val, then_cat, then_val)      Verboten
#   ("D", if_cat, if_val, then_cat, then_val)      Abhaengig (Wenn-Dann)
#   ("C", if_cat, if_val, then_cat, [werte])       Kombinieren
#   ("X", lambda h: <AST>)                         logischer Constraint (ADR-020)


def rule_variants(cats: Cats) -> Dict[str, list]:
    n = list(cats)
    variants: Dict[str, list] = {"ohne": []}
    if len(n) < 2:
        return variants
    a, b = n[0], n[1]
    av, bv = cats[a], cats[b]
    variants["verboten"] = [("F", a, av[0], b, bv[0])]
    if len(bv) > 1:
        variants["abhaengig"] = [("D", a, av[0], b, bv[-1])]
        variants["kombinieren"] = [("C", a, av[0], b, bv[1:])]
    variants["x_verbot_and"] = [("X", lambda h: {"kind": "forbid", "condition": {
        "op": "and", "args": [h.eq(a, av[0]), h.eq(b, bv[0])]}})]
    variants["x_wenn_dann_in"] = [("X", lambda h: {"kind": "implies", "condition": h.eq(a, av[-1]),
                                                   "consequence": h.isin(b, bv[:1])})]
    variants["x_not_or_ne_notin"] = [("X", lambda h: {"kind": "forbid", "condition": {"op": "not", "arg": {
        "op": "or", "args": [h.ne(a, av[0]), h.notin(b, bv[:1])]}}})]
    variants["x_unerreichbar"] = [("X", lambda h: {"kind": "forbid", "condition": h.eq(a, av[0])})]
    variants["x_widerspruch"] = [
        ("X", lambda h: {"kind": "implies", "condition": h.eq(b, bv[0]), "consequence": h.ne(b, bv[0])}),
        ("X", lambda h: {"kind": "implies", "condition": h.ne(b, bv[0]), "consequence": h.eq(b, bv[0])}),
    ]
    if len(n) >= 3:
        c = n[2]
        cv = cats[c]
        # Verkettung: a0 -> b0 und b0 -> c0; damit ist (a0, c != c0) indirekt unmoeglich
        variants["abhaengig_kette"] = [("D", b, bv[0], c, cv[0]), ("D", a, av[0], b, bv[0])]
        variants["x_mehrere_bedingungen"] = [("X", lambda h: {"kind": "implies", "condition": {
            "op": "and", "args": [h.eq(a, av[0]), h.ne(b, bv[0])]}, "consequence": h.eq(c, cv[-1])})]
        variants["x_kette"] = [
            ("X", lambda h: {"kind": "implies", "condition": h.eq(a, av[0]), "consequence": h.eq(b, bv[0])}),
            ("X", lambda h: {"kind": "implies", "condition": h.eq(b, bv[0]), "consequence": h.eq(c, cv[-1])}),
        ]
        variants["gemischt"] = [
            ("F", a, av[-1], c, cv[0]),
            ("C", b, bv[-1], a, av[:2]),
            ("X", lambda h: {"kind": "implies", "condition": h.eq(c, cv[-1]), "consequence": h.notin(b, bv[:1])}),
        ]
    return variants


class _AstHelper:
    def __init__(self, cat_ids, val_ids):
        self.cat_ids, self.val_ids = cat_ids, val_ids

    def _vid(self, c, v):
        return self.val_ids[(self.cat_ids[c], v)]

    def eq(self, c, v):
        return {"op": "eq", "category_id": self.cat_ids[c], "value_id": self._vid(c, v)}

    def ne(self, c, v):
        return {"op": "ne", "category_id": self.cat_ids[c], "value_id": self._vid(c, v)}

    def isin(self, c, vs):
        return {"op": "in", "category_id": self.cat_ids[c], "value_ids": [self._vid(c, v) for v in vs]}

    def notin(self, c, vs):
        return {"op": "not_in", "category_id": self.cat_ids[c], "value_ids": [self._vid(c, v) for v in vs]}


def ids_for(cats: Cats) -> Tuple[Dict[str, int], Dict[tuple, int]]:
    cat_ids = {c: i + 1 for i, c in enumerate(cats)}
    val_ids, n = {}, 100
    for c, vals in cats.items():
        for v in vals:
            n += 1
            val_ids[(cat_ids[c], v)] = n
    return cat_ids, val_ids


def build_engine(cats: Cats, spec: list) -> RuleEngine:
    cat_ids, val_ids = ids_for(cats)
    helper = _AstHelper(cat_ids, val_ids)
    rules = []
    for entry in spec:
        kind = entry[0]
        if kind == "F":
            rules.append(ForbiddenRule(*entry[1:]))
        elif kind == "D":
            rules.append(DependencyRule(*entry[1:]))
        elif kind == "C":
            rules.append(CombineRule(entry[1], entry[2], entry[3], list(entry[4])))
        elif kind == "X":
            rules.append(ConstraintRule(expression=entry[1](helper), category_map=cat_ids, value_map=val_ids))
    return RuleEngine(rules)


# ---------------------------------------------------------------------------
# Definition der Gueltigkeit (unabhaengig von RuleEngine.is_combination_valid)
# ---------------------------------------------------------------------------

def is_valid(engine: RuleEngine, tc: Testfall) -> bool:
    """Vollstaendiger Testfall verletzt keine Regel und keinen Constraint."""
    for r in engine._forbidden_rules:
        if tc.get(r.if_category) == r.if_value and tc.get(r.then_category) == r.then_value:
            return False
    for r in engine._dependency_rules:
        if tc.get(r.if_category) == r.if_value and tc.get(r.then_category) != r.then_value:
            return False
    for r in engine._combine_rules:
        if tc.get(r.if_category) == r.if_value and tc.get(r.then_category) not in r.allowed_values:
            return False
    for r in engine._constraint_rules:
        if r.is_violated(tc):
            return False
    return True


def all_valid(cats: Cats, engine: RuleEngine) -> List[Testfall]:
    names = list(cats)
    result = []
    for combo in itertools.product(*[cats[c] for c in names]):
        tc = dict(zip(names, combo))
        if is_valid(engine, tc):
            result.append(tc)
    return result


def tuples_of(tc: Testfall, names: List[str], t: int):
    for sub in itertools.combinations(names, t):
        yield tuple((c, tc[c]) for c in sub)


def required_tuples(cats: Cats, engine: RuleEngine, t: int) -> set:
    """Alle t-Tupel, die in mindestens einem gueltigen Testfall vorkommen koennen."""
    names = list(cats)
    t = min(t, len(names))
    req = set()
    for tc in all_valid(cats, engine):
        req.update(tuples_of(tc, names, t))
    return req


def missing_tuples(cats: Cats, engine: RuleEngine, cases: List[Testfall], t: int) -> set:
    names = list(cats)
    t = min(t, len(names))
    covered = set()
    for tc in cases:
        covered.update(tuples_of(tc, names, t))
    return required_tuples(cats, engine, t) - covered


def pair_possible(cats: Cats, valid: List[Testfall], cat: str, val: str) -> bool:
    keys = {tuple(sorted(tc.items())) for tc in valid}
    return any(tc[cat] == val and any(tuple(sorted({**tc, cat: w}.items())) in keys
                                      for w in cats[cat] if w != val) for tc in valid)


def has_pair(cats: Cats, cases: List[Testfall], cat: str, val: str) -> bool:
    others = [k for k in cats if k != cat]
    envs = {tuple(tc[k] for k in others) for tc in cases if tc[cat] == val}
    return any(tc[cat] != val and tuple(tc[k] for k in others) in envs for tc in cases)


def post_filter(engine: RuleEngine, cases: List[Testfall]) -> List[Testfall]:
    """Wie services.apply_business_rules: Regeln anwenden, final pruefen, Duplikate weg."""
    out = [tc for tc in engine.apply(list(cases)) if engine.is_combination_valid(tc)]
    seen, result = set(), []
    for tc in out:
        key = tuple(sorted(tc.items()))
        if key not in seen:
            seen.add(key)
            result.append(tc)
    return result


def matrix() -> List[Tuple[str, str]]:
    """(Modell, Variante) fuer die Parametrisierung."""
    return [(m, v) for m, cats in MODELS.items() for v in rule_variants(cats)]


def setup(model: str, variant: str) -> Tuple[Cats, list, RuleEngine]:
    cats = MODELS[model]
    spec = rule_variants(cats)[variant]
    return cats, spec, build_engine(cats, spec)


def check_method(generate: Callable[[Cats, object], List[Testfall]], model: str, variant: str, t: int):
    """Gemeinsame Pruefung: keine verbotenen Testfaelle, volle t-Abdeckung unter den Regeln."""
    cats, spec, engine = setup(model, variant)
    raw = generate(cats, engine if spec else None)
    invalid = [tc for tc in raw if not is_valid(engine, tc)]
    assert not invalid, f"verbotene Testfaelle: {invalid[:3]}"
    final = post_filter(engine, raw)
    assert len(final) == len(raw), "der Generator lieferte Testfaelle, die die Nachfilterung verwirft"
    missing = missing_tuples(cats, engine, final, t)
    assert not missing, f"fehlende {min(t, len(cats))}-Tupel: {sorted(missing)[:5]}"
    if not all_valid(cats, engine):
        assert final == [], "Widerspruch: es darf keinen Testfall geben"
    return cats, engine, final
