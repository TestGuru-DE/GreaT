"""Kombinatorik-Hilfsfunktionen."""
from typing import Dict, List, Optional


def compute_cartesian_size(categories: Dict[str, List[str]]) -> int:
    """Berechnet die Groesse des kartesischen Produkts aller Kategorien.

    Args:
        categories: Mapping von Kategoriename zu Werteliste.

    Returns:
        Produkt der Laengen aller Wertelisten. 1 wenn categories leer.
    """
    size = 1
    for vals in categories.values():
        size *= len(vals)
    return size

def dedupe(testcases: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Entfernt doppelte Testfaelle; die erste Fundstelle und die Reihenfolge bleiben (BUG-4)."""
    from .budget import checkpoint  # BUG B-03: Zeitbudget

    seen = set()
    result = []
    for tc in testcases:
        checkpoint()
        key = tuple(sorted(tc.items()))
        if key not in seen:
            seen.add(key)
            result.append(tc)
    return result


def finalize(tc: Dict[str, str], rule_engine) -> Optional[Dict[str, str]]:
    """Abhaengigkeitsregeln anwenden und danach erneut pruefen (None = ungueltig).

    Ohne Regel-Engine bleibt der Testfall unveraendert.
    """
    if rule_engine is None:
        return tc
    done = rule_engine.apply_dependency_rules(tc)
    return done if rule_engine.is_combination_valid(done) else None
