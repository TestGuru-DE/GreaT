"""
REQ-6009: Seed-basierte Generierung.

Seeds als Startpunkt, nur fehlende Abdeckung ergaenzen.
Unvollstaendige Seeds (None = beliebig) werden passend aufgefuellt.
Seeds gegen Regeln: Warnung + Nutzerentscheidung (nicht stillschweigend entfernen).
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

from combinatorics.supplement import strength_for, supplement_coverage

logger = logging.getLogger("great.combinatorics.seed")


# ---------------------------------------------------------------------------
# Seed validation helpers
# ---------------------------------------------------------------------------

def validate_seeds(
    seeds: List[Dict[str, Optional[str]]],
    categories: Dict[str, List[str]],
    rule_engine=None,
) -> Tuple[List[Dict[str, Optional[str]]], List[str]]:
    """
    Validiert Seeds gegen Kategorien und Regeln.

    Args:
        seeds: Liste von {category_name: value_name | None}
        categories: {category_name: [value1, value2, ...]}
        rule_engine: Optional RuleEngine-Instanz

    Returns:
        (valid_seeds, warnings)
        - valid_seeds: Seeds mit leeren Strings zu None konvertiert,
          fehlende Kategorien als None ergaenzt
        - warnings: Liste von Warnungen (unbekannte Werte, Regelverstoesse, etc.)
    """
    warnings: List[str] = []
    normalized: List[Dict[str, Optional[str]]] = []

    # Duplikat-Prüfung
    seen: set = set()
    duplicate_count = 0

    for i, seed in enumerate(seeds):
        row_num = i + 1
        normalized_seed: Dict[str, Optional[str]] = {}

        # Leere Kategorien als None ergaenzen
        for cat_name in categories:
            val = seed.get(cat_name)
            # Leerer String -> None (beliebig)
            if val == "":
                val = None
            normalized_seed[cat_name] = val

        # Unbekannte Kategorien melden
        unknown_cats = [k for k in seed if k not in categories]
        for uc in unknown_cats:
            warnings.append(
                f"Seed {row_num}: Unbekannte Kategorie '{uc}' ignoriert."
            )

        # Unbekannte Werte melden (aber nicht entfernen)
        for cat_name, val in normalized_seed.items():
            if val is not None and val not in categories[cat_name]:
                warnings.append(
                    f"Seed {row_num}: Wert '{val}' nicht in Kategorie '{cat_name}'."
                )

        # Duplikat-Prüfung
        seed_key = tuple(
            sorted((k, v) for k, v in normalized_seed.items())
        )
        if seed_key in seen:
            duplicate_count += 1
            continue
        seen.add(seed_key)

        normalized.append(normalized_seed)

    if duplicate_count > 0:
        warnings.append(
            f"{duplicate_count} duplizierte Seed(s) entfernt."
        )

    # Regel-Prüfung (nur Warnung, nicht entfernen)
    if rule_engine is not None:
        for i, seed in enumerate(normalized):
            # Nur gueltige Werte pruefen (None = beliebig, noch nicht aufgefuellt)
            partial_tc = {k: v for k, v in seed.items() if v is not None}
            if not rule_engine.is_combination_valid(partial_tc):
                warnings.append(
                    f"Seed {i + 1}: Verstoßt gegen Regel/Constraint "
                    f"({', '.join(f'{k}={v}' for k, v in partial_tc.items())}). "
                    "Nutzer muss entscheiden: trotzdem behalten oder ausschließen."
                )

    return normalized, warnings


# ---------------------------------------------------------------------------
# Fill partial seeds
# ---------------------------------------------------------------------------

def _pair_key(cat_a: str, val_a: str, cat_b: str, val_b: str) -> Tuple[Tuple[str, str], Tuple[str, str]]:
    """Reihenfolgeunabhaengiger Schluessel eines Wertepaars."""
    return tuple(sorted(((cat_a, val_a), (cat_b, val_b))))  # type: ignore[return-value]


def _pairs_of(assignment: Dict[str, Optional[str]]) -> set:
    """Alle Wertepaare der gesetzten Werte einer (Teil-)Belegung."""
    items = [(k, v) for k, v in assignment.items() if v is not None]
    return {_pair_key(a, va, b, vb)
            for i, (a, va) in enumerate(items) for b, vb in items[i + 1:]}


def fill_partial_seeds(
    seeds: List[Dict[str, Optional[str]]],
    categories: Dict[str, List[str]],
    rule_engine=None,
) -> Tuple[List[Dict[str, str]], List[Dict[str, List[str]]]]:
    """
    Fuegt unvollstaendige Seeds auf (None -> konkreter Wert).

    Strategie: Fuer jeden None-Wert den gueltigen Wert waehlen, der die meisten
    noch nicht abgedeckten Wertepaare bringt. Als abgedeckt gelten die Paare der
    fest vorgegebenen Werte aller Seeds und der bereits aufgefuellten Seeds.
    Bei Gleichstand gewinnt der erste gueltige Wert (stabil, deterministisch).

    Args:
        seeds: Normalisierte Seeds (alle Kategorien vorhanden, None = beliebig)
        categories: {category_name: [value1, value2, ...]}
        rule_engine: Optional RuleEngine-Instanz

    Returns:
        (filled_seeds, filled_fields_list)
        - filled_seeds: Alle None durch konkrete Werte ersetzt
        - filled_fields_list: Pro Seed Liste der Kategorien, die aufgefuellt wurden
    """
    filled_seeds: List[Dict[str, str]] = []
    filled_fields_list: List[Dict[str, List[str]]] = []

    covered: set = set()
    for seed in seeds:
        covered |= _pairs_of(seed)

    for seed in seeds:
        filled_fields: List[str] = []
        filled_seed: Dict[str, str] = {}

        for cat_name in categories:
            val = seed[cat_name]
            if val is not None:
                filled_seed[cat_name] = val
            else:
                filled_fields.append(cat_name)
                # Gueltiger Wert mit der groessten neuen Paarabdeckung; bewertet gegen alle
                # bekannten Werte dieses Seeds (auch spaeter folgende feste Werte)
                context = {k: v for k, v in seed.items() if v is not None}
                context.update(filled_seed)
                filled_seed[cat_name] = _choose_fill_value(
                    cat_name, filled_seed, categories, rule_engine,
                    covered_pairs=covered, context=context,
                )

        # Dependency-Regeln anwenden
        if rule_engine is not None:
            filled_seed = rule_engine.apply_dependency_rules(filled_seed)

        covered |= _pairs_of(filled_seed)
        filled_seeds.append(filled_seed)
        filled_fields_list.append({"filled_fields": filled_fields})

    return filled_seeds, filled_fields_list


def _choose_fill_value(
    cat_name: str,
    partial_seed: Dict[str, str],
    categories: Dict[str, List[str]],
    rule_engine=None,
    covered_pairs: Optional[set] = None,
    context: Optional[Dict[str, str]] = None,
) -> str:
    """
    Waehle einen Wert fuer eine None-Zelle.

    1. Nur Werte, die mit den bereits gesetzten Werten (partial_seed) keine Regel verletzen.
    2. Mit covered_pairs: der Wert, der zusammen mit den bekannten Werten (context, sonst
       partial_seed) die meisten noch nicht abgedeckten Paare bringt.
    3. Bei Gleichstand bzw. ohne covered_pairs (z. B. stabile Neugenerierung): der erste
       gueltige Wert in der Reihenfolge der Kategorie.
    """
    candidates = list(categories[cat_name])

    valid_candidates = []
    for val in candidates:
        test_tc = dict(partial_seed)
        test_tc[cat_name] = val
        if rule_engine is None or rule_engine.is_combination_valid(test_tc):
            valid_candidates.append(val)

    if not valid_candidates:
        # Fallback: erster Wert (wird im Report als Warnung markiert)
        logger.warning(
            "Kein gueltiger Wert fuer Kategorie '%s' gefunden. "
            "Erster Wert wird verwendet.",
            cat_name,
        )
        return candidates[0]

    if covered_pairs is None:
        return valid_candidates[0]

    known = {k: v for k, v in (context if context is not None else partial_seed).items()
             if k != cat_name and v is not None}

    def new_pairs(val: str) -> int:
        return sum(1 for other, other_val in known.items()
                   if _pair_key(cat_name, val, other, other_val) not in covered_pairs)

    # max() liefert bei Gleichstand den ersten Kandidaten
    return max(valid_candidates, key=new_pairs)


# ---------------------------------------------------------------------------
# Main seed generation
# ---------------------------------------------------------------------------

def seed_generation(
    seeds: List[Dict[str, str]],
    categories: Dict[str, List[str]],
    strategy: str,
    t_strength: int = 2,
    rule_engine=None,
    deadline: Optional[float] = None,
    result_category_names: Optional[List[str]] = None,
) -> Tuple[List[Dict[str, str]], List[Dict[str, List[str]]]]:
    """
    Generiert Testfaelle aus Seeds + Ergaenzung fuer fehlende Abdeckung.

    Args:
        seeds: Vollstaendige Seeds (alle None bereits aufgefuellt)
        categories: {category_name: [value1, value2, ...]}
        strategy: "pairwise" | "t_wise" | "each" | "linear" | "all"
        t_strength: Strength fuer t_wise (default 2)
        rule_engine: Optional RuleEngine-Instanz
        deadline: Optional Unix-Timestamp fuer Timeout
        result_category_names: Liste von Ergebnis-Kategorienamen

    Returns:
        (testcases, filled_fields_list)
        - testcases: Liste von {category: value, origin: "seed"|"supplemented"}
        - filled_fields_list: Pro Seed, welche Felder aufgefuellt wurden
    """
    # Wenn keine Seeds: normale Generierung
    if not seeds:
        return _generate_normal(
            categories, strategy, t_strength, rule_engine, deadline
        ), []

    # Mark Seeds mit origin="seed"
    seed_tcs: List[Dict[str, str]] = []
    for seed in seeds:
        tc = dict(seed)
        tc["origin"] = "seed"
        seed_tcs.append(tc)

    # Berechne aktuelle Abdeckung der Seeds
    active_cats = {
        name: vals
        for name, vals in categories.items()
        if name not in (result_category_names or [])
    }

    if not active_cats:
        return seed_tcs, []

    # Seeds ohne origin-Feld fuer Coverage-Berechnung
    seed_assignments = [
        {k: v for k, v in tc.items() if k != "origin"}
        for tc in seed_tcs
    ]

    # BUG K-10/K-11: nur fehlende, erreichbare Tupel der gewaehlten Staerke ergaenzen
    t = strength_for(strategy, t_strength, len(active_cats))
    supplemented = supplement_coverage(seed_assignments, active_cats, t, rule_engine)
    for tc in supplemented:
        tc["origin"] = "supplemented"
    return seed_tcs + supplemented, []


def _generate_normal(
    categories: Dict[str, List[str]],
    strategy: str,
    t_strength: int,
    rule_engine=None,
    deadline: Optional[float] = None,
) -> List[Dict[str, str]]:
    """Normale Generierung ohne Seeds."""
    from combinatorics import all_combinations, each_choice, ipo, linear_expansion, t_wise

    result: List[Dict[str, str]] = []

    if strategy == "pairwise":
        result = ipo.generate(categories, rule_engine=rule_engine, deadline=deadline)
    elif strategy == "t_wise":
        result = t_wise.generate(
            categories, t=t_strength, rule_engine=rule_engine
        )
    elif strategy == "each":
        result = each_choice.generate(categories, rule_engine=rule_engine)
    elif strategy == "linear":
        result = linear_expansion.generate(categories, rule_engine=rule_engine)
    elif strategy == "all":
        result = all_combinations.generate(categories)
    else:
        result = ipo.generate(categories, rule_engine=rule_engine, deadline=deadline)

    # Markieren als "generated" (nicht seed/supplemented)
    for tc in result:
        tc["origin"] = "generated"

    return result
