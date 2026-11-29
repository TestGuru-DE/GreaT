# REQ-0805: Risikogewichtete Testfall-Generierung als Fokus-Testfaelle
#
# Gewichte:
#   Jede Kategorie hat ein Gewicht w_c (Standard 1), jeder Wert ein Gewicht r_v (Standard 1).
#   Anteil eines Werts am Gesamtrisiko:
#       e(v) = (w_c / Summe aller w) * (r_v / Summe der r in seiner Kategorie)
#   Beispiel: Kategorien "Gewicht" 3 und "Zone" 1, Werte "leicht" 1 und "schwer" 3:
#       e(schwer) = 3/4 * 3/4 = 9/16
#
# Fokus-Testfaelle:
#   Jeder Testfall prueft gezielt einen Wert. Ein Wert ist in etwa N * e(v) Testfaellen der
#   gepruefte Wert (mindestens einmal). Im ersten Fokus-Testfall stehen die uebrigen Kategorien
#   auf ihrem Default; weitere Fokus-Testfaelle desselben Werts pruefen ihn in anderem Umfeld
#   (riskanteste andere Werte zuerst), damit keine identischen Testfaelle entstehen.
#   Regeln und Constraints werden eingehalten (BUG K-07).
from __future__ import annotations

import math
from typing import Optional

from .budget import checkpoint  # BUG B-03

Weighted = dict[str, list[tuple[str, int]]]


def risk_shares(categories: Weighted, category_weights: Optional[dict[str, int]] = None) -> dict[tuple[str, str], float]:
    """Anteil jedes Werts am Gesamtrisiko: {(Kategorie, Wert): Anteil}; Summe 1."""
    cw = {c: max(1, int((category_weights or {}).get(c, 1) or 1)) for c in categories if categories[c]}
    total = sum(cw.values())
    shares: dict[tuple[str, str], float] = {}
    for cat, values in categories.items():
        if not values:
            continue
        value_total = sum(max(1, int(w or 1)) for _, w in values)
        for value, w in values:
            shares[(cat, value)] = cw[cat] / total * max(1, int(w or 1)) / value_total
    return shares


def suggested_count(shares: dict[tuple[str, str], float]) -> int:
    """Kleinste Anzahl, bei der jeder Wert nach seinem Anteil mindestens einmal drankommt."""
    if not shares:
        return 0
    smallest = min(shares.values())
    return max(len(shares), math.ceil(1 / smallest - 1e-9))


def allocate(shares: dict[tuple[str, str], float], count: int) -> dict[tuple[str, str], int]:
    """Fokus-Testfaelle je Wert: proportional zum Anteil, jeder Wert mindestens einmal,
    Summe = max(count, Anzahl Werte). Ausgleich nach dem groessten Rest (deterministisch)."""
    keys = list(shares)
    n = max(count, len(keys))
    ideal = {k: n * shares[k] for k in keys}
    quota = {k: max(1, math.floor(ideal[k])) for k in keys}
    order = {k: i for i, k in enumerate(keys)}
    while sum(quota.values()) < n:
        k = max(keys, key=lambda x: (ideal[x] - quota[x], -order[x]))
        quota[k] += 1
    while sum(quota.values()) > n:
        candidates = [x for x in keys if quota[x] > 1]
        k = min(candidates, key=lambda x: (ideal[x] - quota[x], order[x]))
        quota[k] -= 1
    return quota


def generate(
    categories: Weighted,
    rule_engine=None,
    *,
    category_weights: Optional[dict[str, int]] = None,
    defaults: Optional[dict[str, str]] = None,
    count: Optional[int] = None,
) -> list[dict[str, str]]:
    """Risikogewichtete Fokus-Testfaelle (REQ-0805).

    Args:
        categories: {Kategorie: [(Wert, Wertgewicht), ...]} in Tabellenreihenfolge.
        rule_engine: Optional; Regeln und Constraints werden eingehalten.
        category_weights: {Kategorie: Gewicht}; fehlende Kategorien zaehlen als 1.
        defaults: {Kategorie: Default-Wert} fuer das Umfeld; sonst der erste Wert.
        count: gewuenschte Anzahl Testfaelle; ohne Angabe der Vorschlag (suggested_count).

    Returns:
        Testfaelle; jeder erreichbare Wert kommt mindestens einmal vor.
    """
    categories = {c: v for c, v in categories.items() if v}
    if not categories:
        return []
    shares = risk_shares(categories, category_weights)
    n = count if count else suggested_count(shares)
    quota = allocate(shares, n)

    # Umfeld je Kategorie: Default zuerst, dann nach Anteil absteigend
    preference: dict[str, list[str]] = {}
    for cat, values in categories.items():
        names = [v for v, _ in values]
        default = (defaults or {}).get(cat)
        default = default if default in names else names[0]
        rest = sorted((v for v in names if v != default), key=lambda v: -shares[(cat, v)])
        preference[cat] = [default] + rest
    cat_share = {c: sum(shares[(c, v)] for v, _ in categories[c]) for c in categories}

    checker = None
    if rule_engine is not None:
        from .feasibility import FeasibilityChecker
        checker = FeasibilityChecker({c: [v for v, _ in vals] for c, vals in categories.items()}, rule_engine)
        if not checker.is_satisfiable():
            return []

    def finalize(candidate: dict[str, str]) -> Optional[dict[str, str]]:
        if rule_engine is None:
            return candidate
        done = rule_engine.apply_dependency_rules(candidate)
        return done if rule_engine.is_combination_valid(done) else None

    result: list[dict[str, str]] = []
    seen: set = set()

    def add(tc: dict[str, str]) -> bool:
        key = tuple(sorted(tc.items()))
        if key in seen:
            return False
        seen.add(key)
        result.append(tc)
        return True

    # Riskanteste Werte zuerst
    for (cat, value) in sorted(quota, key=lambda k: -shares[k]):
        checkpoint()  # BUG B-03: Zeitbudget
        others = sorted((c for c in categories if c != cat), key=lambda c: -cat_share[c])
        space = math.prod(len(preference[c]) for c in others) if others else 1
        attempts = min(space, quota[(cat, value)] * 20 + 200)
        found = 0
        for k in range(attempts):
            if found >= quota[(cat, value)]:
                break
            checkpoint()  # BUG B-03: Zeitbudget
            # k-tes Umfeld als gemischtes Zahlensystem ueber die anderen Kategorien
            candidate, rest = {}, k
            for c in others:
                candidate[c] = preference[c][rest % len(preference[c])]
                rest //= len(preference[c])
            candidate[cat] = value
            done = finalize({c: candidate[c] for c in categories})
            if done is not None and done.get(cat) == value and add(done):
                found += 1
        if found == 0 and checker is not None and not any(tc.get(cat) == value for tc in result):
            # Wert nur in einem besonderen Umfeld gueltig: passenden Testfall suchen
            completed = checker.complete({cat: value}, preference)
            if completed is not None:
                add(completed)
    return result


def compute_testcase_risk(testcase: dict[str, str], category_risk_map: dict[str, list[tuple[str, int]]]) -> float:
    """REQ-3034: Summiert den Risiko-Score eines Testfalls kategorie-gescoped.

    Fuer jede Kategorie im Testfall wird der zugewiesene Wert in der jeweiligen
    Kategorie-Werteliste (NICHT global/flach) nachgeschlagen und dessen risk_weight
    aufsummiert. Fehlt der Wert oder die Kategorie in category_risk_map, zaehlt er
    als 0 (kein KeyError). Es wird KEIN max(1, weight)-Floor angewendet (das ist
    Coverage-Semantik aus generate()/REQ-0805, nicht Risiko-Semantik).
    """
    total = 0.0
    for cat_name, value in testcase.items():
        checkpoint()  # BUG B-03: Zeitbudget
        weighted_values = category_risk_map.get(cat_name)
        if not weighted_values:
            continue
        for candidate_value, weight in weighted_values:
            checkpoint()  # BUG B-03: Zeitbudget
            if candidate_value == value:
                total += weight
                break
    return total


def sort_by_risk_descending(
    testcases: list[dict[str, str]], category_risk_map: dict[str, list[tuple[str, int]]]
) -> list[dict[str, str]]:
    """REQ-3034: Sortiert Testfaelle absteigend nach kumuliertem Risiko-Score.

    Eigenstaendige, von generate() getrennte Sortierfunktion. Deterministischer
    Tie-Break bei Punktgleichheit: urspruenglicher Listenindex aufsteigend
    (explizit im Sortierschluessel, nicht nur implizite Stabilitaet).
    Muss VOR sort_testcases_error_last() aufgerufen werden, damit dessen
    Fehlerwert-Vorrang (REQ-3018) die finale Reihenfolge dominiert.
    """
    indexed = list(enumerate(testcases))
    indexed.sort(key=lambda pair: (-compute_testcase_risk(pair[1], category_risk_map), pair[0]))
    return [tc for _, tc in indexed]
