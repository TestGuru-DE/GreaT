"""Risikobasierte Generierung gegen die Definition pruefen.

Regel (ISTQB CTFL 4.0 Kap. 5.2): Risikostufe aus Wahrscheinlichkeit und Auswirkung;
hoehere Risiken werden intensiver und zuerst getestet. In G.R.E.A.T.: Fokus-Testfaelle
je Wert nach Anteil am Gesamtrisiko, jeder erreichbare Wert mindestens einmal; Regeln
und Constraints werden eingehalten (ein hohes Risiko macht nichts Verbotenes testbar).
"""
import pytest

from combinatorics.risk_based import allocate, generate, risk_shares
from combinatorics_oracle import MODELS, check_method, is_valid, matrix, setup


def _weighted(cats):
    return {c: [(v, i + 1) for i, v in enumerate(vals)] for c, vals in cats.items()}


@pytest.mark.parametrize("model,variant", matrix())
def test_risikobasiert_jeder_erreichbare_wert_ohne_verbotene_testfaelle(model, variant):
    check_method(lambda c, e: generate(_weighted(c), rule_engine=e), model, variant, t=1)


def test_risikobasiert_jeder_wert_mindestens_seine_fokus_quote():
    """Hoeheres Risiko -> mehr Fokus-Testfaelle (Quote steigt mit dem Gewicht); jeder Wert
    kommt mindestens so oft vor wie seine Quote. Das Umfeld der Fokus-Testfaelle steht auf
    dem Default (sonst erster Wert), deshalb zaehlt die Quote, nicht die Gesamthaeufigkeit."""
    cats = MODELS["viele_werte"]
    weighted = _weighted(cats)
    quota = allocate(risk_shares(weighted), 200)
    cases = generate(weighted, count=200)
    assert len(cases) == 200
    for c, vals in cats.items():
        quotas = [quota[(c, v)] for v in vals]
        assert quotas == sorted(quotas) and quotas[0] < quotas[-1]
        for v in vals:
            assert sum(tc[c] == v for tc in cases) >= quota[(c, v)]


@pytest.mark.parametrize("variant", ["gemischt", "x_kette", "x_unerreichbar"])
def test_risikobasiert_viele_testfaelle_bleiben_gueltig(variant):
    cats, spec, engine = setup("viele_werte", variant)
    cases = generate(_weighted(cats), rule_engine=engine, count=200)
    assert cases and all(is_valid(engine, tc) for tc in cases)
    assert len({tuple(sorted(tc.items())) for tc in cases}) == len(cases)


def test_risikobasiert_quote_summe_und_mindestens_eins():
    quota = allocate(risk_shares(_weighted(MODELS["ungleich"])), 30)
    assert sum(quota.values()) == 30 and min(quota.values()) >= 1
