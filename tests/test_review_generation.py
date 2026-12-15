"""Code-Review 2.4.1: Regel-Engine, Abschluss der Strategien, leere Kategorien."""
import pytest

from combinatorics import all_combinations, each_choice, ipo, linear_expansion, mcdc, t_wise
from combinatorics.utils import dedupe, finalize
from core.rules.rule_engine import DependencyRule, RuleEngine


# --- RuleEngine.apply bis zum Fixpunkt --------------------------------------

def test_apply_resolves_dependency_chain_independent_of_order():
    # Reihenfolge absichtlich "falsch herum": B->C steht vor A->B
    engine = RuleEngine([
        DependencyRule("B", "b1", "C", "c1"),
        DependencyRule("A", "a1", "B", "b1"),
    ])
    assert engine.apply([{"A": "a1", "B": "b2", "C": "c2"}]) == [{"A": "a1", "B": "b1", "C": "c1"}]


def test_apply_matches_apply_dependency_rules():
    engine = RuleEngine([
        DependencyRule("C", "c1", "D", "d1"),
        DependencyRule("B", "b1", "C", "c1"),
        DependencyRule("A", "a1", "B", "b1"),
    ])
    tc = {"A": "a1", "B": "b2", "C": "c2", "D": "d2"}
    assert engine.apply([tc]) == [engine.apply_dependency_rules(tc)]


# --- gemeinsame Helfer -------------------------------------------------------

def test_dedupe_keeps_first_occurrence_and_order():
    tcs = [{"A": "1", "B": "x"}, {"B": "x", "A": "1"}, {"A": "2", "B": "x"}]
    assert dedupe(tcs) == [{"A": "1", "B": "x"}, {"A": "2", "B": "x"}]


class _ChangingEngine:
    """Abhängigkeit setzt einen Wert, der danach als ungültig gilt."""
    _combine_rules = _forbidden_rules = _constraint_rules = []
    _dependency_rules = ["x"]

    def is_combination_valid(self, tc):
        return tc.get("B") != "verboten"

    def apply_dependency_rules(self, tc):
        tc = dict(tc)
        if tc.get("A") == "a1":
            tc["B"] = "verboten"
        return tc


def test_finalize_revalidates_after_dependencies():
    assert finalize({"A": "a1", "B": "b1"}, _ChangingEngine()) is None
    assert finalize({"A": "a2", "B": "b1"}, _ChangingEngine()) == {"A": "a2", "B": "b1"}
    assert finalize({"A": "a1"}, None) == {"A": "a1"}


def test_ipo_drops_testcases_invalid_after_dependencies():
    cats = {"A": ["a1", "a2"], "B": ["b1", "b2"]}
    result = ipo.generate(cats, rule_engine=_ChangingEngine())
    assert result
    assert all(tc["B"] != "verboten" for tc in result)


# --- leere Kategorie: leeres Ergebnis statt Absturz -------------------------

EMPTY = {"A": ["a1", "a2"], "B": []}


@pytest.mark.parametrize("module", [mcdc, linear_expansion, each_choice])
@pytest.mark.parametrize("with_engine", [False, True])
def test_empty_category_returns_no_testcases(module, with_engine):
    engine = RuleEngine([]) if with_engine else None
    assert module.generate(EMPTY, rule_engine=engine) == []


def test_empty_category_consistent_with_other_strategies():
    assert t_wise.generate(EMPTY, t=2) == []
    assert ipo.generate(EMPTY) == []
    assert all_combinations.generate(EMPTY) == []
