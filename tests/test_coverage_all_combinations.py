"""All Combinations gegen die Definition pruefen.

Regel: kartesisches Produkt; unter Regeln genau alle gueltigen Kombinationen, keine
verbotene, und bei Widerspruch keine. Der Generator selbst kennt keine Regeln; die
Nachfilterung der Generierung (services.apply_business_rules) muss genau die gueltige
Menge uebrig lassen.
"""
import math

import pytest

from combinatorics import all_combinations
from combinatorics_oracle import MODELS, all_valid, matrix, post_filter, setup


@pytest.mark.parametrize("model", list(MODELS))
def test_all_combinations_ohne_regeln_ist_das_kartesische_produkt(model):
    cats = MODELS[model]
    cases = all_combinations.generate(cats)
    assert len(cases) == math.prod(len(v) for v in cats.values())
    assert len({tuple(sorted(tc.items())) for tc in cases}) == len(cases)


@pytest.mark.parametrize("model,variant", matrix())
def test_all_combinations_mit_regeln_genau_die_gueltigen(model, variant):
    cats, spec, engine = setup(model, variant)
    final = post_filter(engine, all_combinations.generate(cats))
    assert {tuple(sorted(tc.items())) for tc in final} == {tuple(sorted(tc.items())) for tc in all_valid(cats, engine)}
