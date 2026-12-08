"""Lineare Expansion (Base Choice) unter Regeln und Constraints.

Regel (Ammann/Offutt; Grindal/Offutt/Mellin): Basistest aus gueltigen Basiswerten, je
weiterem Wert ein Test, der nur in dieser Kategorie abweicht. Mit Constraints: der
Basistest muss gueltig sein (naechstgelegene gueltige Kombination); ist eine
Ein-Wert-Abweichung verboten, wird der Wert in einem Testfall geprueft, der so wenig
wie moeglich von der Basis abweicht. Kein Testfall verletzt Regeln, jeder erreichbare
Wert kommt vor. (Der Basistestfall aus Defaults ist in
test_linear_expansion_base_choice.py abgesichert.)
"""
import pytest

from combinatorics import linear_expansion
from combinatorics_oracle import all_valid, check_method, matrix, setup


def _distance(a, b):
    return sum(a[k] != b[k] for k in a)


@pytest.mark.parametrize("model,variant", matrix())
def test_linear_jeder_erreichbare_wert_ohne_verbotene_testfaelle(model, variant):
    check_method(lambda c, e: linear_expansion.generate(c, rule_engine=e), model, variant, t=1)


@pytest.mark.parametrize("model,variant", matrix())
def test_linear_basis_und_abweichungen_so_nah_wie_moeglich(model, variant):
    cats, spec, engine = setup(model, variant)
    cases = linear_expansion.generate(cats, rule_engine=engine if spec else None)
    valid = all_valid(cats, engine)
    if not cases:
        assert not valid
        return
    base = cases[0]
    wish = {c: v[0] for c, v in cats.items()}
    assert _distance(base, wish) == min(_distance(tc, wish) for tc in valid)
    for k, vals in cats.items():
        for val in vals:
            reachable = [v for v in valid if v[k] == val]
            if not reachable:
                continue
            best = min(_distance(v, base) for v in reachable)
            got = min(_distance(tc, base) for tc in cases if tc[k] == val)
            assert got == best, f"{k}={val}: Abstand {got}, moeglich {best}"
