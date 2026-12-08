"""
Lineare Expansion ? REQ-0803
ISTQB/Base Choice: Ein Basistestfall (erster Wert jeder Kategorie = Default-Wert, siehe
services.linear_categories) + je ein Testfall pro abweichendem Wert.
Genau ein Wert weicht vom Standard ab, alle anderen Werte sind Standardwerte.

REQ-3040: Constraint-aware Generierung optional via rule_engine.
"""
import itertools
from typing import Dict, List, Optional
from .budget import checkpoint  # BUG B-03


def _deduplicate(testcases: list[dict]) -> list[dict]:
    """Entfernt Duplikate aus Testfall-Liste (BUG-4 Fix)."""
    seen = set()
    result = []
    for tc in testcases:
        checkpoint()  # BUG B-03: Zeitbudget
        key = tuple(sorted(tc.items()))
        if key not in seen:
            seen.add(key)
            result.append(tc)
    return result


def _finalize_if_valid(rule_engine, candidate: Dict[str, str]):
    """Wendet Dependencies an und verwirft danach ung?ltige Kombinationen."""
    finalized = rule_engine.apply_dependency_rules(candidate)
    if not rule_engine.is_combination_valid(finalized):
        return None
    return finalized


def _find_valid_testcase_for_value(
    categories: Dict[str, List[str]],
    keys: List[str],
    rule_engine,
    target_key: str,
    target_value: str,
    basis: Optional[Dict[str, str]] = None,
):
    """Findet deterministisch einen final gueltigen Testfall fuer einen Zielwert.

    Gesucht wird so nah wie moeglich am Basistestfall (Constrained Base Choice): erst mit
    einer weiteren abweichenden Kategorie, dann mit zwei usw. Ohne Basis gilt der erste
    Wert jeder Kategorie als Basis.
    """
    if basis is None:
        basis = {k: categories[k][0] for k in keys}
    others = [k for k in keys if k != target_key]
    for distance in range(0, len(others) + 1):
        checkpoint()  # BUG B-03: Zeitbudget
        for changed in itertools.combinations(others, distance):
            checkpoint()  # BUG B-03: Zeitbudget
            alternatives = [[v for v in categories[k] if v != basis[k]] for k in changed]
            for vals in itertools.product(*alternatives):
                checkpoint()  # BUG B-03: Zeitbudget
                raw_candidate = dict(basis)
                raw_candidate[target_key] = target_value
                raw_candidate.update(zip(changed, vals))
                candidate = _finalize_if_valid(rule_engine, raw_candidate)
                if candidate is not None and candidate.get(target_key) == target_value:
                    return candidate
    # Abhaengigkeitsregeln koennen den Zielwert erst ueber andere Werte erzeugen
    for combo in itertools.product(*[categories[k] for k in keys]):
        checkpoint()  # BUG B-03: Zeitbudget
        candidate = _finalize_if_valid(rule_engine, {k: v for k, v in zip(keys, combo)})
        if candidate is not None and candidate.get(target_key) == target_value:
            return candidate
    return None


def generate(categories: Dict[str, List[str]], rule_engine=None) -> List[Dict[str, str]]:
    """
    Erzeugt Testf?lle nach dem Prinzip der linearen Expansion.

    Algorithmus:
    1. Basisfall: erster Wert jeder Kategorie
    2. F?r jede Kategorie, f?r jeden nicht-ersten Wert:
       Basisfall kopieren, diesen einen Wert ersetzen ? neuer Testfall

    Anzahl Testf?lle: 1 + Summe(len(Werte_i) - 1 f?r alle Kategorien i)
    
    REQ-3040: Mit rule_engine werden ung?ltige Testf?lle ?bersprungen und
    Dependencies angewendet.
    
    Args:
        categories: Dict[str, List[str]] ? Kategorien mit Werten
        rule_engine: Optional[RuleEngine] ? Regeln zur Constraint-Pr?fung
    
    Returns:
        Liste von Testf?llen (Dict[str, str])
    """
    if not categories:
        return []

    keys = list(categories.keys())
    basis: Dict[str, str] = {k: categories[k][0] for k in keys}
    
    # REQ-3040: Basisfall auf G?ltigkeit pr?fen
    if rule_engine is not None:
        basis = _finalize_if_valid(rule_engine, basis)
        if basis is None:
            # Versuche einen g?ltigen Basisfall zu finden
            basis = _find_valid_base(categories, keys, rule_engine)
            if basis is None:
                # Kein g?ltiger Basisfall m?glich
                return []
    
    result: List[Dict[str, str]] = [dict(basis)]

    for key in keys:
        checkpoint()  # BUG B-03: Zeitbudget
        werte = categories[key]
        for wert in werte[1:]:  # alle au?er dem ersten (Standard-)Wert
            checkpoint()  # BUG B-03: Zeitbudget
            tc = dict(basis)
            tc[key] = wert
            
            # REQ-3040: Constraint-Check
            if rule_engine is not None:
                tc = _finalize_if_valid(rule_engine, tc)
                if tc is None:
                    # ?berspringe ung?ltige Kombination
                    continue
            
            result.append(tc)

    if rule_engine is not None:
        # Jeder Wert braucht einen eigenen Testfall, der so wenig wie moeglich von der Basis
        # abweicht. Kommt er nur in einem Ersatztestfall eines anderen Werts vor (mit mehr
        # Abweichungen als noetig), erhaelt er einen naeheren eigenen Testfall.
        def distance(tc: Dict[str, str]) -> int:
            return sum(1 for k in keys if tc.get(k) != basis[k])

        for key in keys:
            checkpoint()  # BUG B-03: Zeitbudget
            for value in categories[key]:
                checkpoint()  # BUG B-03: Zeitbudget
                present = [distance(tc) for tc in result if tc.get(key) == value]
                if present and min(present) <= 1:
                    continue  # Basis oder direkte Abweichung: naeher geht es nicht
                candidate = _find_valid_testcase_for_value(categories, keys, rule_engine, key, value, basis)
                if candidate is None:
                    continue
                if not present or distance(candidate) < min(present):
                    result.append(candidate)

    return _deduplicate(result)


def _find_valid_base(categories: Dict[str, List[str]], keys: List[str], rule_engine) -> Optional[Dict[str, str]]:
    """
    REQ-3040: Sucht einen g?ltigen Basisfall wenn der Standard-Basisfall (alle ersten Werte) ung?ltig ist.
    
    Sucht den naechstgelegenen gueltigen Basisfall: zuerst mit einem abweichenden Wert, dann
    mit zwei usw. (frueher nur ein abweichender Wert; war erst eine Belegung mit mehreren
    Abweichungen gueltig, lieferte die Lineare Expansion gar keinen Testfall).
    """
    basis = {k: categories[k][0] for k in keys}

    for distance in range(1, len(keys) + 1):
        checkpoint()  # BUG B-03: Zeitbudget
        for changed in itertools.combinations(keys, distance):
            checkpoint()  # BUG B-03: Zeitbudget
            for vals in itertools.product(*[categories[k][1:] for k in changed]):
                checkpoint()  # BUG B-03: Zeitbudget
                candidate = dict(basis)
                candidate.update(zip(changed, vals))
                candidate = _finalize_if_valid(rule_engine, candidate)
                if candidate is not None:
                    return candidate

    # Kein gueltiger Basisfall moeglich
    return None
