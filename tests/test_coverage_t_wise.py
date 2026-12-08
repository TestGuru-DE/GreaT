"""N-wise (3-wise, 4-wise) gegen die Definition pruefen.

Regel (NIST ACTS, Kuhn/Kacker/Lei): Fuer je t Kategorien kommt jede gueltige
Wertekombination mindestens einmal vor; t >= Anzahl Kategorien ist All Combinations.
Unmoegliche t-Tupel (auch ueber verkettete Constraints) gehoeren nicht zum Ziel und
duerfen keine Testfaelle ohne Abdeckungsgewinn erzeugen.
"""
import itertools
import time

import pytest

from combinatorics import t_wise
from combinatorics.budget import time_budget
from combinatorics.feasibility import FeasibilityChecker
from combinatorics_oracle import all_valid, build_engine, check_method, matrix, setup


@pytest.mark.parametrize("t", [2, 3, 4])
@pytest.mark.parametrize("model,variant", matrix())
def test_t_wise_jedes_gueltige_tupel_ohne_verbotene_testfaelle(model, variant, t):
    check_method(lambda c, e: t_wise.generate(c, t=t, rule_engine=e), model, variant, t=t)


@pytest.mark.parametrize("model,variant", [("gleich_3x3", "ohne"), ("gleich_3x3", "x_kette"),
                                           ("viele_werte", "verboten"), ("viele_werte", "gemischt")])
def test_t_wise_t1_jeder_erreichbare_wert(model, variant):
    check_method(lambda c, e: t_wise.generate(c, t=1, rule_engine=e), model, variant, t=1)


@pytest.mark.parametrize("variant", ["ohne", "verboten", "abhaengig", "x_kette", "gemischt"])
def test_t_gleich_kategorienzahl_ist_genau_die_menge_der_gueltigen(variant):
    cats, spec, engine = setup("gleich_3x3", variant)
    got = {tuple(sorted(tc.items())) for tc in t_wise.generate(cats, t=3, rule_engine=engine if spec else None)}
    assert got == {tuple(sorted(tc.items())) for tc in all_valid(cats, engine)}


def _grosses_modell():
    cats = {f"P{i}": [f"p{i}_{j}" for j in range(5)] for i in range(7)}  # 78125 Kombinationen
    spec = [("X", lambda h: {"kind": "implies", "condition": h.eq("P0", "p0_0"), "consequence": h.eq("P1", "p1_0")}),
            ("X", lambda h: {"kind": "implies", "condition": h.eq("P1", "p1_0"), "consequence": h.eq("P2", "p2_4")})]
    return cats, build_engine(cats, spec)


def _fehlende(cats, engine, cases, t):
    names = list(cats)
    covered = {tuple((c, tc[c]) for c in sub) for tc in cases for sub in itertools.combinations(names, t)}
    checker = FeasibilityChecker(cats, engine)
    missing = []
    for sub in itertools.combinations(names, t):
        for vals in itertools.product(*[cats[c] for c in sub]):
            tup = tuple(zip(sub, vals))
            if tup not in covered and checker.is_feasible(dict(tup)):
                missing.append(tup)
    return missing


def test_t_wise_grosses_modell_constraint_kette_ohne_leerlauf():
    """Bug: indirekt unmoegliche Paare blieben im Ziel; es entstanden ueber 1000 Testfaelle
    ohne Abdeckungsgewinn (statt rund 50), 3-wise lief ins Zeitlimit."""
    cats, engine = _grosses_modell()
    start = time.time()
    with time_budget(time.time() + 60):
        cases = t_wise.generate(cats, t=2, rule_engine=engine)
    assert time.time() - start < 20
    assert len(cases) < 80
    assert not _fehlende(cats, engine, cases, 2)
    assert all(tc["P1"] == "p1_0" and tc["P2"] == "p2_4" for tc in cases if tc["P0"] == "p0_0")


def test_t_wise_grosses_modell_ist_reproduzierbar():
    """Bug: die Kandidaten-Stichprobe grosser Modelle war zufaellig (jede Generierung anders)."""
    cats = {f"P{i}": [f"p{i}_{j}" for j in range(5)] for i in range(7)}
    first = t_wise.generate(cats, t=2)
    assert first == t_wise.generate(cats, t=2)
    assert not _fehlende(cats, None, first, 2)


def test_t_wise_widerspruch_liefert_nichts():
    cats, spec, engine = setup("viele_werte", "x_widerspruch")
    assert t_wise.generate(cats, t=3, rule_engine=engine) == []
