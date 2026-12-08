"""Pairwise (2-wise) gegen die Definition pruefen.

Regel (NIST SP 800-142, Ammann/Offutt): Jedes Wertepaar zweier Kategorien kommt in
mindestens einem Testfall vor. Verbotene Paare sind kein Ziel, auch nicht solche, die
erst ueber verkettete Regeln unmoeglich werden. Bei zwei Kategorien ist Pairwise
gleich All Combinations.
"""
import itertools

import pytest

from combinatorics import ipo
from combinatorics_oracle import MODELS, build_engine, check_method, matrix, missing_tuples


@pytest.mark.parametrize("model,variant", matrix())
def test_pairwise_jedes_gueltige_paar_ohne_verbotene_testfaelle(model, variant):
    check_method(lambda c, e: ipo.generate(c, rule_engine=e), model, variant, t=2)


def test_pairwise_untergrenze_produkt_der_zwei_groessten():
    cats = MODELS["ungleich"]
    sizes = sorted((len(v) for v in cats.values()), reverse=True)
    assert len(ipo.generate(cats)) >= sizes[0] * sizes[1]


def test_pairwise_zwei_kategorien_gleich_all_combinations():
    cats = {"A": ["a1", "a2", "a3"], "B": ["b1", "b2"]}
    got = {tuple(sorted(tc.items())) for tc in ipo.generate(cats)}
    assert got == {tuple(sorted({"A": a, "B": b}.items())) for a, b in itertools.product(*cats.values())}


def test_pairwise_grosses_modell_volle_abdeckung_unter_constraint_kette():
    cats = {f"P{i}": [f"p{i}_{j}" for j in range(5)] for i in range(7)}
    spec = [("X", lambda h: {"kind": "implies", "condition": h.eq("P0", "p0_0"), "consequence": h.eq("P1", "p1_0")}),
            ("X", lambda h: {"kind": "implies", "condition": h.eq("P1", "p1_0"), "consequence": h.eq("P2", "p2_4")})]
    engine = build_engine(cats, spec)
    cases = ipo.generate(cats, rule_engine=engine)
    # Brute Force ueber 78125 Kombinationen waere zu langsam: die Regel-Kategorien genuegen
    sub = {c: cats[c] for c in ("P0", "P1", "P2")}
    assert not missing_tuples(sub, build_engine(sub, spec), [{c: tc[c] for c in sub} for tc in cases], 2)
    assert all(tc["P2"] == "p2_4" for tc in cases if tc["P0"] == "p0_0")
    assert len(cases) < 80
