"""
MC/DC (Modified Condition/Decision Coverage) Kombinatorik
REQ-3044

MC/DC ist ein Testabdeckungskriterium aus DO-178C (Avionik) und ISO 26262 (Automotive).
Es stellt sicher, dass jede Bedingung (Kategorie/Wert) unabhängig das Ergebnis beeinflussen kann.

Algorithmus:
1. Baseline-Testfall: erster Wert jeder Kategorie
2. Für jede Kategorie K:
   - Für jeden Wert v ∈ K (außer dem Baseline-Wert):
     - Erzeuge Variante: Baseline mit K=v (alle anderen wie Baseline)
3. Duplikate entfernen
4. Constraint-aware (REQ-3040): Verbieten die Regeln Baseline oder Variante, wird das
   Unabhaengigkeitspaar in dem Umfeld gebildet, das am wenigsten von der Baseline abweicht
   (zwei gueltige Testfaelle, die sich nur in dieser Kategorie unterscheiden). Gibt es
   kein solches Umfeld, wird der Wert in einem gueltigen Testfall geprueft (ohne Paar).

Für n Kategorien mit je 2 Werten: exakt n+1 Testfälle.
Für Kategorien mit >2 Werten: entsprechend mehr Variationen.

Referenzen:
- DO-178C: Software Considerations in Airborne Systems and Equipment Certification
- ISO 26262: Road vehicles — Functional safety
"""

from typing import Dict, List, Optional
from .budget import checkpoint  # BUG B-03
from .utils import finalize


def generate(categories: Dict[str, List[str]], rule_engine=None) -> List[Dict[str, str]]:
    """
    Modified Condition/Decision Coverage (MC/DC) nach DO-178C / ISO 26262.
    
    Erzeugt einen Baseline-Testfall + Variationen für jeden Wert jeder Kategorie.
    Jeder Wert erscheint in mindestens einem Pärchen mit sonst identischer Belegung.
    
    Das MC/DC-Kriterium verlangt:
    - Jede Bedingung (Kategorie) muss unabhängig das Ergebnis beeinflussen
    - Es existiert ein Testpaar das sich NUR in dieser Bedingung unterscheidet
    
    Args:
        categories: Dict[str, List[str]] – Kategorien mit Werten
        rule_engine: Optional[RuleEngine] – Regeln zur Constraint-Prüfung (REQ-3040)
    
    Returns:
        Liste von Testfällen (Dict[str, str])
    
    Beispiel:
        >>> cats = {"Auth": ["On", "Off"], "HTTPS": ["True", "False"]}
        >>> generate(cats)
        [
            {"Auth": "On", "HTTPS": "True"},      # Baseline
            {"Auth": "Off", "HTTPS": "True"},     # Auth-Variation
            {"Auth": "On", "HTTPS": "False"},     # HTTPS-Variation
        ]
    
    Komplexität (ohne Regeln):
        O(n * m) wobei n = Anzahl Kategorien, m = max. Werte pro Kategorie

    Constraint-Awareness (REQ-3040):
        - Ungültige Baseline → naechstgelegene gueltige Baseline
        - Ungültige Variation → Paar im naechstgelegenen gueltigen Umfeld
          (nur Regel-Kategorien werden variiert)
        - Kein Paar moeglich → Wert in einem gueltigen Testfall; values_without_pair() nennt ihn
        - Dependencies werden angewendet und danach erneut geprueft
    """
    # Leere Kategorie: kein vollstaendiger Testfall moeglich (wie T-Wise und Pairwise)
    if not categories or any(len(v) == 0 for v in categories.values()):
        return []

    keys = list(categories.keys())

    # Schritt 1: Baseline-Testfall (erster Wert jeder Kategorie)
    baseline = {k: categories[k][0] for k in keys}

    if rule_engine is None:
        testcases = [baseline]
        seen = {_tc_to_key(baseline)}
        for cat in keys:
            checkpoint()  # BUG B-03: Zeitbudget
            for val in categories[cat]:
                if val == baseline[cat]:
                    continue
                variant = dict(baseline)
                variant[cat] = val
                if _tc_to_key(variant) not in seen:
                    testcases.append(variant)
                    seen.add(_tc_to_key(variant))
        return testcases

    # REQ-3040: Baseline gueltig machen (naechstgelegene gueltige Belegung, ohne Suchgrenze)
    baseline = _finalize(rule_engine, baseline) or _find_valid_baseline(categories, keys, rule_engine)
    if baseline is None:
        return []  # kein einziger gueltiger Testfall (widerspruechliche Regeln)

    from .feasibility import FeasibilityChecker
    checker = FeasibilityChecker(categories, rule_engine)
    testcases = [baseline]
    seen = {_tc_to_key(baseline)}

    def add(tc: Dict[str, str]) -> None:
        key = _tc_to_key(tc)
        if key not in seen:
            seen.add(key)
            testcases.append(tc)

    # Schritt 2: je Wert ein Unabhaengigkeitspaar (zwei Testfaelle, die sich nur in dieser
    # Kategorie unterscheiden). Zuerst mit der Baseline; verbieten die Regeln das, in einem
    # Umfeld, das moeglichst wenig von der Baseline abweicht.
    for cat in keys:
        checkpoint()  # BUG B-03: Zeitbudget
        if len(categories[cat]) < 2:
            continue
        for val in categories[cat]:
            checkpoint()  # BUG B-03: Zeitbudget
            if _has_pair(testcases, keys, cat, val):
                continue
            if not checker.is_feasible({cat: val}):
                continue  # Wert kommt in keinem gueltigen Testfall vor
            pair = _find_pair(categories, keys, cat, val, baseline, rule_engine, checker.relevant)
            if pair is not None:
                for tc in pair:
                    add(tc)
                continue
            # Kein Paar moeglich: den Wert wenigstens in einem gueltigen Testfall pruefen
            if not any(tc[cat] == val for tc in testcases):
                single = _find_valid_with(categories, keys, cat, val, baseline, rule_engine)
                if single is not None:
                    add(single)

    return testcases


def _finalize(rule_engine, candidate: Dict[str, str]) -> Optional[Dict[str, str]]:
    """Abhaengigkeiten anwenden, danach erneut pruefen (None = ungueltig)."""
    return finalize(candidate, rule_engine)


def _has_pair(testcases: List[Dict[str, str]], keys: List[str], cat: str, val: str) -> bool:
    """Gibt es zwei Testfaelle, die sich nur in cat unterscheiden, einer davon mit cat=val?"""
    others = [k for k in keys if k != cat]
    envs = {tuple(tc[k] for k in others) for tc in testcases if tc[cat] == val}
    return any(tc[cat] != val and tuple(tc[k] for k in others) in envs for tc in testcases)


def _environments(categories: Dict[str, List[str]], keys: List[str], cat: str, baseline: Dict[str, str],
                  relevant: List[str]):
    """Umfelder (Belegung der uebrigen Kategorien), nach Abstand zur Baseline geordnet.

    Variiert werden nur Kategorien, die in Regeln vorkommen; die anderen beeinflussen die
    Gueltigkeit nicht und bleiben auf dem Baseline-Wert.
    """
    from itertools import combinations, product
    others = [k for k in keys if k != cat]
    varying = [k for k in others if k in set(relevant)]
    for distance in range(0, len(varying) + 1):
        for changed in combinations(varying, distance):
            alternatives = [[v for v in categories[k] if v != baseline[k]] for k in changed]
            for vals in product(*alternatives):
                checkpoint()  # BUG B-03: Zeitbudget
                env = {k: baseline[k] for k in others}
                env.update(zip(changed, vals))
                yield env


def _find_pair(categories, keys, cat, val, baseline, rule_engine, relevant):
    """Unabhaengigkeitspaar fuer cat=val im naechstgelegenen moeglichen Umfeld, sonst None."""
    for env in _environments(categories, keys, cat, baseline, relevant):
        first = _finalize(rule_engine, {**env, cat: val})
        if first is None or first[cat] != val:
            continue
        for other in categories[cat]:
            if other == val:
                continue
            second = _finalize(rule_engine, {**env, cat: other})
            if second is None or second[cat] != other:
                continue
            if all(first[k] == second[k] for k in keys if k != cat):
                return first, second
    return None


def _find_valid_with(categories, keys, cat, val, baseline, rule_engine):
    """Irgendein gueltiger Testfall mit cat=val (moeglichst nah an der Baseline)."""
    from .feasibility import FeasibilityChecker
    checker = FeasibilityChecker(categories, rule_engine)
    preferences = {k: [baseline[k]] for k in keys if k != cat}
    tc = checker.complete({cat: val}, preferences)
    if tc is None:
        return None
    tc = _finalize(rule_engine, tc)
    return tc if tc is not None and tc[cat] == val else None


def _tc_to_key(tc: Dict[str, str]) -> tuple:
    """
    Konvertiert Testfall zu hashbarem Tupel für Duplikatprüfung.
    
    Args:
        tc: Testfall als Dict
        
    Returns:
        Tupel von sortierten (key, value) Paaren
    """
    return tuple(sorted(tc.items()))


def _find_valid_baseline(categories: Dict[str, List[str]], keys: List[str], rule_engine) -> Optional[Dict[str, str]]:
    """Naechstgelegene gueltige Baseline, wenn die Standard-Baseline (erste Werte) ungueltig ist.

    Frueher wurden nur die ersten 100 Kombinationen probiert; lag die erste gueltige
    weiter hinten, lieferte MC/DC gar keinen Testfall.
    """
    from .feasibility import FeasibilityChecker
    checker = FeasibilityChecker(categories, rule_engine)
    if not checker.is_satisfiable():
        return None
    first = {k: categories[k][0] for k in keys}
    from .linear_expansion import _find_valid_base
    base = _find_valid_base(categories, keys, rule_engine)
    if base is None:  # nur ueber Abhaengigkeiten erreichbar: Machbarkeitssuche
        base = checker.complete({}, {k: [first[k]] for k in keys})
        base = _finalize(rule_engine, base) if base is not None else None
    return base


def values_without_pair(categories: Dict[str, List[str]], testcases: List[Dict[str, str]]) -> List[tuple]:
    """(Kategorie, Wert) fuer Werte, die vorkommen, aber kein Unabhaengigkeitspaar haben.

    Ein Unabhaengigkeitspaar sind zwei Testfaelle, die sich nur in dieser Kategorie
    unterscheiden. Fehlt es, verbieten die Regeln jedes passende Umfeld; das muss der
    Anwender wissen (NASA/TM-2001-210876: unmoegliche Paare ausweisen, nicht zaehlen).
    """
    keys = list(categories)
    rows = [tc for tc in testcases if all(k in tc for k in keys)]
    missing = []
    for cat in keys:
        if len(categories[cat]) < 2:
            continue
        for val in categories[cat]:
            if any(tc[cat] == val for tc in rows) and not _has_pair(rows, keys, cat, val):
                missing.append((cat, val))
    return missing
