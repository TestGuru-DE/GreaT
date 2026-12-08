"""Each Choice (1-wise) gegen die Definition pruefen.

Regel (Ammann/Offutt, ISTQB): Jeder Wert jeder Kategorie kommt in mindestens einem
Testfall vor. Untergrenze ist die groesste Werteanzahl. Unter Regeln und Constraints
wird jeder Wert gefordert, der in einem gueltigen Testfall vorkommen kann.
"""
import pytest

from combinatorics import each_choice
from combinatorics_oracle import MODELS, check_method, matrix


@pytest.mark.parametrize("model,variant", matrix())
def test_each_choice_jeder_erreichbare_wert_ohne_verbotene_testfaelle(model, variant):
    check_method(lambda c, e: each_choice.generate(c, rule_engine=e), model, variant, t=1)


@pytest.mark.parametrize("model", list(MODELS))
def test_each_choice_ohne_regeln_genau_die_untergrenze(model):
    cats = MODELS[model]
    cases = each_choice.generate(cats)
    assert len(cases) == max(len(v) for v in cats.values())
    assert all(set(tc) == set(cats) for tc in cases)


def test_each_choice_ist_deterministisch():
    cats = MODELS["ungleich"]
    assert each_choice.generate(cats) == each_choice.generate(cats)
