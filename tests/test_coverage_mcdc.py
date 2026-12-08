"""MC/DC gegen die Definition pruefen.

Regel (Chilenski/Miller 1994, NASA/TM-2001-210876): Jede Bedingung beeinflusst das
Ergebnis nachweislich unabhaengig; Nachweis ist ein Testfallpaar, das sich nur in
dieser Bedingung unterscheidet (Unique-Cause). Fuer n zweiwertige Bedingungen sind
n+1 Testfaelle das Minimum. In G.R.E.A.T. ist jede Kategorie eine Bedingung, jeder
Wert braucht ein solches Paar. Verbieten die Regeln das Paar um die Baseline, gilt
ein anderes gueltiges Umfeld; ist gar keins moeglich, wird das gemeldet.
"""
import pytest

from combinatorics import mcdc
from combinatorics_oracle import MODELS, all_valid, build_engine, check_method, has_pair, matrix, pair_possible, setup


@pytest.mark.parametrize("model,variant", matrix())
def test_mcdc_jedes_moegliche_unabhaengigkeitspaar(model, variant):
    cats, engine, final = check_method(lambda c, e: mcdc.generate(c, rule_engine=e), model, variant, t=1)
    valid = all_valid(cats, engine)
    for cat, vals in cats.items():
        if len(vals) < 2:
            continue
        for val in vals:
            if pair_possible(cats, valid, cat, val):
                assert has_pair(cats, final, cat, val), f"kein Paar fuer {cat}={val}"
            else:
                assert (cat, val) in mcdc.values_without_pair(cats, final) or not any(
                    tc[cat] == val for tc in final)


def test_mcdc_n_plus_1_bei_zweiwertigen_bedingungen():
    cats = MODELS["bool6"]
    assert len(mcdc.generate(cats)) == len(cats) + 1


def test_mcdc_baseline_weit_hinten_trotzdem_gefunden():
    """Bug: nur die ersten 100 Kombinationen wurden als Baseline probiert; lag die erste
    gueltige dahinter, lieferte MC/DC keinen einzigen Testfall."""
    cats, spec, engine = setup("viele_werte", "x_unerreichbar")
    cases = mcdc.generate(cats, rule_engine=engine)
    assert cases and all(tc["P0"] != "p0_0" for tc in cases)
    for cat, vals in cats.items():
        for val in vals:
            if (cat, val) != ("P0", "p0_0"):
                assert has_pair(cats, cases, cat, val)


def test_mcdc_abhaengigkeit_in_grossem_modell():
    cats, spec, engine = setup("viele_werte", "abhaengig")
    cases = mcdc.generate(cats, rule_engine=engine)
    assert cases and all(tc["P1"] == "p1_3" for tc in cases if tc["P0"] == "p0_0")


def test_mcdc_werte_ohne_paar_werden_benannt():
    """Kann ein Wert nur in einem Umfeld vorkommen, in dem kein anderer Wert seiner Kategorie
    erlaubt ist, gibt es kein Unabhaengigkeitspaar; values_without_pair nennt ihn."""
    cats = {"A": ["a1", "a2"], "B": ["b1", "b2"]}
    spec = [("D", "B", "b2", "A", "a2"), ("D", "A", "a2", "B", "b2")]  # a2 genau dann, wenn b2
    engine = build_engine(cats, spec)
    cases = mcdc.generate(cats, rule_engine=engine)
    assert {tuple(sorted(tc.items())) for tc in cases} == {(("A", "a1"), ("B", "b1")), (("A", "a2"), ("B", "b2"))}
    assert set(mcdc.values_without_pair(cats, cases)) == {("A", "a1"), ("A", "a2"), ("B", "b1"), ("B", "b2")}


def test_mcdc_widerspruch_liefert_nichts():
    cats, spec, engine = setup("gleich_3x3", "x_widerspruch")
    assert mcdc.generate(cats, rule_engine=engine) == []
