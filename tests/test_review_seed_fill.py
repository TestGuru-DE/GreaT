"""Code-Review 2.4.1: Auffüllen unvollständiger Seeds nach echter Paarabdeckung."""
from combinatorics.seed_generation import _choose_fill_value, fill_partial_seeds
from core.rules.rule_engine import ForbiddenRule, RuleEngine

CATS = {"A": ["a1", "a2"], "B": ["b1", "b2", "b3"]}


def test_fill_prefers_value_with_new_pair():
    seeds = [{"A": "a1", "B": "b1"}, {"A": "a1", "B": None}]
    filled, _ = fill_partial_seeds(seeds, CATS)
    assert filled[1] == {"A": "a1", "B": "b2"}


def test_fill_counts_pairs_of_earlier_filled_seeds():
    seeds = [{"A": "a1", "B": None}, {"A": "a1", "B": None}, {"A": "a1", "B": None}]
    filled, _ = fill_partial_seeds(seeds, CATS)
    assert [tc["B"] for tc in filled] == ["b1", "b2", "b3"]


def test_fill_considers_later_fixed_values_of_same_seed():
    # B ist frei, C ist fest; (b1, c1) gibt es schon -> b2 bringt ein neues Paar
    cats = {"A": ["a1"], "B": ["b1", "b2"], "C": ["c1"]}
    seeds = [{"A": "a1", "B": "b1", "C": "c1"}, {"A": None, "B": None, "C": "c1"}]
    filled, _ = fill_partial_seeds(seeds, cats)
    assert filled[1]["B"] == "b2"


def test_fill_tie_keeps_first_valid_value():
    filled, _ = fill_partial_seeds([{"A": "a2", "B": None}], CATS)
    assert filled[0]["B"] == "b1"


def test_fill_respects_rules():
    engine = RuleEngine([ForbiddenRule("A", "a1", "B", "b2")])
    seeds = [{"A": "a1", "B": "b1"}, {"A": "a1", "B": None}]
    filled, _ = fill_partial_seeds(seeds, CATS, engine)
    assert filled[1]["B"] == "b3"


def test_choose_fill_value_without_coverage_info_is_first_valid():
    # Ohne Abdeckungsinformation (z. B. stabile Neugenerierung): erster gültiger Wert
    assert _choose_fill_value("B", {"A": "a1"}, CATS) == "b1"
    engine = RuleEngine([ForbiddenRule("A", "a1", "B", "b1")])
    assert _choose_fill_value("B", {"A": "a1"}, CATS, engine) == "b2"
