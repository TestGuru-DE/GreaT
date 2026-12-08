"""Regel-Engine: alle Varianten der Regeln und Constraints gegen die Definition.

Regeln (Handbuch 5.2-5.4): Verboten (A=x und B=y nie zusammen), Abhaengig (Wenn A=x, dann
B=y), Kombinieren (Wenn A=x, dann B in [..]). Constraints (5.7): forbid/implies mit
=, !=, IN, NOT IN, UND, ODER, NICHT, mehrere Bedingungen, Widersprueche.

1. Vollstaendige Testfaelle: is_combination_valid entspricht genau der Definition.
2. Teilbelegungen (waehrend der Generierung): eine Teilbelegung wird nur verworfen, wenn
   KEIN gueltiger Testfall sie enthaelt (sonst gingen erreichbare Tupel verloren).
3. Machbarkeit (FeasibilityChecker): genau die Teilbelegungen, die in einem gueltigen
   Testfall vorkommen, auch ueber verkettete Regeln.
4. Nachfilterung (RuleEngine.apply): verwirft verbotene Testfaelle, laesst gueltige
   unveraendert; Abhaengigkeiten werden auch verkettet bis zum Fixpunkt angewendet.
"""
import itertools

import pytest

from combinatorics.feasibility import FeasibilityChecker
from combinatorics_oracle import MODELS, all_valid, is_valid, matrix, post_filter, setup
from core.rules.rule_engine import DependencyRule, RuleEngine


def _partials(cats, max_size=2):
    names = list(cats)
    for size in range(1, max_size + 1):
        for sub in itertools.combinations(names, size):
            for vals in itertools.product(*[cats[c] for c in sub]):
                yield dict(zip(sub, vals))


@pytest.mark.parametrize("model,variant", matrix())
def test_vollstaendige_testfaelle_genau_nach_definition(model, variant):
    cats, _spec, engine = setup(model, variant)
    for combo in itertools.product(*cats.values()):
        tc = dict(zip(cats, combo))
        assert engine.is_combination_valid(tc) == is_valid(engine, tc), tc


@pytest.mark.parametrize("model,variant", matrix())
def test_teilbelegung_nie_faelschlich_verworfen_und_machbarkeit_exakt(model, variant):
    cats, _spec, engine = setup(model, variant)
    valid = all_valid(cats, engine)
    checker = FeasibilityChecker(cats, engine)
    for partial in _partials(cats, max_size=min(3, len(cats))):
        reachable = any(all(tc[c] == v for c, v in partial.items()) for tc in valid)
        if reachable:
            assert engine.is_combination_valid(partial), partial
        assert checker.is_feasible(partial) == reachable, partial


@pytest.mark.parametrize("model,variant", matrix())
def test_nachfilterung_laesst_gueltige_unveraendert_und_verwirft_verbotene(model, variant):
    cats, _spec, engine = setup(model, variant)
    valid = all_valid(cats, engine)
    assert post_filter(engine, valid) == valid
    every = [dict(zip(cats, combo)) for combo in itertools.product(*cats.values())]
    assert all(is_valid(engine, tc) for tc in post_filter(engine, every))


def test_abhaengigkeiten_verkettet_bis_zum_fixpunkt():
    engine = RuleEngine([DependencyRule("B", "b1", "C", "c1"), DependencyRule("A", "a1", "B", "b1")])
    assert engine.apply_dependency_rules({"A": "a1", "B": "b2", "C": "c2"}) == {"A": "a1", "B": "b1", "C": "c1"}


def test_widersprechende_abhaengigkeiten_terminieren_und_bleiben_ungueltig():
    engine = RuleEngine([DependencyRule("A", "a1", "B", "b1"), DependencyRule("A", "a1", "B", "b2")])
    tc = engine.apply_dependency_rules({"A": "a1", "B": "b3"})
    assert not engine.is_combination_valid(tc)
    assert not FeasibilityChecker({"A": ["a1"], "B": ["b1", "b2", "b3"]}, engine).is_satisfiable()


@pytest.mark.parametrize("model", [m for m in MODELS if len(MODELS[m]) >= 2])
def test_widerspruch_hat_keinen_gueltigen_testfall(model):
    cats, _spec, engine = setup(model, "x_widerspruch")
    assert all_valid(cats, engine) == []
    assert not FeasibilityChecker(cats, engine).is_satisfiable()
