"""Hoechstens ein Fehlerwert je Testfall (Negativtests nach ISTQB / PICT "~").

Treffen in einem Testfall mehrere Fehlerwerte zusammen, verdeckt der erste Fehler die weiteren:
das System bricht ab, die anderen werden nie geprueft. Deshalb:

1. Die gewaehlte Strategie arbeitet nur mit den gueltigen Werten.
2. Jeder Fehlerwert erhaelt einen eigenen Testfall; die uebrigen Kategorien stehen auf gueltigen
   Werten (Default-Wert, sonst erster gueltiger Wert; verbietet eine Regel das, ein passender
   Testfall der Generierung).
3. Bei Each Choice folgt zuletzt ein Sammel-Negativtestfall mit allen Fehlerwerten zugleich
   (bei mehreren Fehlerwerten je Kategorie so viele, bis jeder einmal dabei war).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

Testfall = Dict[str, str]


def split_errors(catmap: Dict[str, List[str]], error_by_cat: Dict[str, List[str]]
                 ) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
    """Trennt gueltige Werte und Fehlerwerte.

    Kategorien ohne gueltigen Wert behalten ihre Werte (dort ist keine Trennung moeglich).
    """
    valid: Dict[str, List[str]] = {}
    errors: Dict[str, List[str]] = {}
    for cat, values in catmap.items():
        errs = [v for v in values if v in set(error_by_cat.get(cat, []))]
        ok = [v for v in values if v not in set(errs)]
        if errs and ok:
            valid[cat] = ok
            errors[cat] = errs
        else:
            valid[cat] = list(values)
    return valid, errors


def _valid(tc: Testfall, rule_engine) -> bool:
    return rule_engine is None or rule_engine.is_combination_valid(tc)


def build_error_cases(
    base_cases: List[Testfall],
    valid: Dict[str, List[str]],
    errors: Dict[str, List[str]],
    defaults: Optional[Dict[str, str]] = None,
    rule_engine=None,
    combined: bool = False,
) -> Tuple[List[Testfall], List[str]]:
    """Ergaenzt die gueltigen Testfaelle um je einen Testfall pro Fehlerwert (und ggf. Sammel-Negativtestfaelle).

    Returns:
        (alle Testfaelle, Hinweise)
    """
    defaults = defaults or {}
    template = {cat: (defaults[cat] if defaults.get(cat) in vals else vals[0]) for cat, vals in valid.items()}
    cases = [dict(tc) for tc in base_cases]
    warnings: List[str] = []

    for cat, errs in errors.items():
        for err in errs:
            for candidate in [template, *base_cases]:
                tc = {**candidate, cat: err}
                if _valid(tc, rule_engine):
                    cases.append(tc)
                    break
            else:
                warnings.append(
                    f"Fehlerwert '{err}' ({cat}) kann wegen der Regeln in keinem Testfall geprueft werden.")

    if combined and len(errors) >= 2:
        rounds = max(len(v) for v in errors.values())
        for i in range(rounds):
            tc = dict(template)
            for cat, errs in errors.items():
                tc[cat] = errs[min(i, len(errs) - 1)]
            if not _valid(tc, rule_engine):
                warnings.append("Sammel-Negativtestfall mit allen Fehlerwerten ist wegen der Regeln nicht moeglich.")
                break
            if tc not in cases:
                cases.append(tc)
    return cases, warnings


def error_count(tc: Testfall, errors: Dict[str, List[str]]) -> int:
    return sum(1 for cat, errs in errors.items() if tc.get(cat) in errs)


def move_combined_last(cases: List[Testfall], errors: Dict[str, List[str]]) -> List[Testfall]:
    """Sammel-Negativtestfaelle (mehrere Fehlerwerte) ans Ende, Reihenfolge sonst unveraendert."""
    single = [tc for tc in cases if error_count(tc, errors) < 2]
    multi = [tc for tc in cases if error_count(tc, errors) >= 2]
    return single + multi
