"""
REQ-3039: T-Wise Kombinatorik (parametrisiertes N-wise Testing)

Generiert Testfälle nach N-wise Coverage:
- t=1: Each Choice (jeder Wert mindestens einmal)
- t=2: Pairwise (alle 2-Tupel abgedeckt)
- t=3: Triple-wise (alle 3-Tupel abgedeckt)
- t >= len(categories): Kartesisches Produkt

Constraint-aware über RuleEngine: ungültige Tuples werden aus Coverage-Ziel entfernt.
"""
from itertools import combinations, product
from typing import Dict, List, Optional, Set, Tuple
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


def generate(categories: Dict[str, List[str]], t: int = 2, rule_engine=None) -> List[Dict[str, str]]:
    """
    Generiert Testfälle nach T-Wise Coverage.
    
    Args:
        categories: Dict[str, List[str]] – Kategorien mit Werten
        t: int – Coverage-Stärke (t=1: each, t=2: pairwise, t=3: triple-wise, ...)
        rule_engine: Optional[RuleEngine] – Regeln zur Constraint-Prüfung
    
    Returns:
        Liste von Testfällen (Dict[str, str])
    
    Raises:
        ValueError: wenn t < 1
    """
    if t < 1:
        raise ValueError(f"t muss >= 1 sein, bekam: {t}")
    
    if not categories or any(len(v) == 0 for v in categories.values()):
        return []
    
    cat_names = list(categories.keys())
    n_cats = len(cat_names)
    
    # Sonderfall: t=1 → Each Choice
    if t == 1:
        return _deduplicate(_generate_each_choice(categories, cat_names, rule_engine))
    
    # Sonderfall: t >= n → Kartesisches Produkt
    if t >= n_cats:
        return _deduplicate(_generate_cartesian(categories, cat_names, rule_engine))
    
    # Hauptfall: t-wise Coverage mit Greedy
    return _deduplicate(_generate_t_wise_greedy(categories, cat_names, t, rule_engine))


def _checker(categories, rule_engine):
    """Machbarkeitspruefung (None ohne Regeln): nur Tupel, die in einem vollstaendigen
    gueltigen Testfall vorkommen koennen, gehoeren zum Abdeckungsziel (NIST ACTS / PICT)."""
    if rule_engine is None:
        return None
    from .feasibility import FeasibilityChecker
    return FeasibilityChecker(categories, rule_engine)


def _finalize(tc, rule_engine):
    """Abhaengigkeiten anwenden und danach erneut pruefen (None = ungueltig)."""
    if rule_engine is None:
        return tc
    done = rule_engine.apply_dependency_rules(tc)
    return done if rule_engine.is_combination_valid(done) else None


def _generate_each_choice(
    categories: Dict[str, List[str]], 
    cat_names: List[str], 
    rule_engine
) -> List[Dict[str, str]]:
    """Generiert Each Choice Coverage (t=1)."""
    # Jeder Wert jeder Kategorie muss mindestens einmal vorkommen
    covered_values = {cat: set() for cat in cat_names}
    testcases = []
    max_len = max(len(v) for v in categories.values())
    
    # Greedy: Baue Testfälle bis alle Werte abgedeckt
    for i in range(max_len * 2):  # Safety-Factor für Constraints
        checkpoint()  # BUG B-03: Zeitbudget
        tc = {}
        
        # Wähle für jede Kategorie einen noch nicht abgedeckten Wert (wenn möglich)
        for cat in cat_names:
            checkpoint()  # BUG B-03: Zeitbudget
            vals = categories[cat]
            uncovered = [v for v in vals if v not in covered_values[cat]]
            if uncovered:
                tc[cat] = uncovered[i % len(uncovered)]
            else:
                tc[cat] = vals[i % len(vals)]
        
        # Constraint-Check
        if rule_engine is not None:
            if not rule_engine.is_combination_valid(tc):
                # Versuche alternatives Assignment
                tc = _find_valid_alternative(tc, categories, cat_names, rule_engine)
                if tc is None:
                    continue
            tc = _finalize(tc, rule_engine)
            if tc is None:
                continue
        
        # Markiere abgedeckte Werte
        for cat in cat_names:
            checkpoint()  # BUG B-03: Zeitbudget
            covered_values[cat].add(tc[cat])
        
        testcases.append(tc)
        
        # Abbruch: alle Werte abgedeckt
        if all(len(covered_values[cat]) == len(categories[cat]) for cat in cat_names):
            break

    # Fehlende, aber erreichbare Werte gezielt nachziehen
    checker = _checker(categories, rule_engine)
    for cat in cat_names:
        for val in categories[cat]:
            checkpoint()  # BUG B-03: Zeitbudget
            if val in covered_values[cat]:
                continue
            if checker is None:
                tc = {c: (val if c == cat else categories[c][0]) for c in cat_names}
            else:
                tc = checker.complete({cat: val})
                tc = _finalize(tc, rule_engine) if tc is not None else None
            if tc is None or tc.get(cat) != val:
                continue
            testcases.append(tc)
            for c in cat_names:
                covered_values[c].add(tc[c])
    
    return testcases


def _generate_cartesian(
    categories: Dict[str, List[str]], 
    cat_names: List[str], 
    rule_engine
) -> List[Dict[str, str]]:
    """Generiert kartesisches Produkt (t >= n)."""
    testcases = []
    
    for values in product(*[categories[cat] for cat in cat_names]):
        checkpoint()  # BUG B-03: Zeitbudget
        tc = {cat: val for cat, val in zip(cat_names, values)}
        
        # Constraint-Check (Abhaengigkeiten anwenden, danach erneut pruefen)
        if rule_engine is not None:
            if not rule_engine.is_combination_valid(tc):
                continue
            tc = _finalize(tc, rule_engine)
            if tc is None:
                continue
        
        testcases.append(tc)
    
    return testcases


def _generate_t_wise_greedy(
    categories: Dict[str, List[str]], 
    cat_names: List[str], 
    t: int, 
    rule_engine
) -> List[Dict[str, str]]:
    """Generiert T-Wise Coverage mit Greedy-Algorithmus."""
    
    checker = _checker(categories, rule_engine)

    # 1. Baue Coverage-Ziel: alle machbaren t-Tupel
    uncovered_tuples = _build_coverage_goal(categories, cat_names, t, rule_engine, checker)
    
    if not uncovered_tuples:
        return []
    
    testcases = []
    import random
    rng = random.Random(4711)  # reproduzierbar: gleiche Eingabe, gleiche Testfaelle
    large = _is_large_space(categories)
    candidates = None if large else _candidates(categories, cat_names, rule_engine)

    # 2. Greedy: Wähle Testfälle, die maximale Coverage bringen.
    # Bringt kein Kandidat mehr etwas (Stichprobe bei grossen Modellen), werden die
    # restlichen Tupel gezielt vervollstaendigt; so ist die Abdeckung garantiert und
    # es entstehen keine Testfaelle ohne Abdeckungsgewinn.
    while uncovered_tuples:
        checkpoint()  # BUG B-03: Zeitbudget
        pool = candidates if not large else _candidates(categories, cat_names, rule_engine, rng)
        best_tc = _find_best_testcase(cat_names, t, uncovered_tuples, pool)
        if best_tc is None:
            break
        testcases.append(best_tc)
        uncovered_tuples -= _extract_covered_tuples(best_tc, cat_names, t)

    for tup in sorted(uncovered_tuples):
        checkpoint()  # BUG B-03: Zeitbudget
        if tup not in uncovered_tuples:
            continue
        partial = dict(zip(tup[:t], tup[t:]))
        tc = _complete(categories, cat_names, t, partial, uncovered_tuples, rule_engine, checker)
        if tc is None:
            continue  # nur bei erschoepftem Suchbudget denkbar
        testcases.append(tc)
        uncovered_tuples -= _extract_covered_tuples(tc, cat_names, t)

    return testcases


def _complete(categories, cat_names, t, partial, uncovered, rule_engine, checker):
    """Ergaenzt ein Tupel zu einem gueltigen Testfall; je Kategorie der Wert, der die
    meisten offenen Tupel mit abdeckt (AETG-Prinzip)."""
    tc = dict(partial)
    for cat in cat_names:
        if cat in tc:
            continue
        best, best_gain = None, -1
        for val in categories[cat]:
            cand = {**tc, cat: val}
            if checker is not None and not checker.is_feasible(cand):
                continue
            gain = sum(1 for sub in combinations([c for c in cat_names if c in cand], t)
                       if cat in sub and (sub + tuple(cand[c] for c in sub)) in uncovered)
            if gain > best_gain:
                best, best_gain = val, gain
        if best is None:
            return None
        tc[cat] = best
    return _finalize({c: tc[c] for c in cat_names}, rule_engine)


def _build_coverage_goal(
    categories: Dict[str, List[str]], 
    cat_names: List[str], 
    t: int, 
    rule_engine,
    checker=None,
) -> Set[Tuple]:
    """
    Baut Coverage-Ziel: alle gültigen t-Tupel.
    
    Returns:
        Set von Tuples: (cat1, cat2, ..., catT, val1, val2, ..., valT)
    """
    goal = set()
    
    # Für jede Kombination von t Kategorien
    for cat_subset in combinations(cat_names, t):
        checkpoint()  # BUG B-03: Zeitbudget
        # Für jede Wert-Kombination dieser Kategorien
        value_lists = [categories[cat] for cat in cat_subset]
        
        for value_tuple in product(*value_lists):
            checkpoint()  # BUG B-03: Zeitbudget
            # Constraint-Check
            if rule_engine is not None:
                partial = {cat: val for cat, val in zip(cat_subset, value_tuple)}
                if not rule_engine.is_combination_valid(partial):
                    continue
                # Ueber verkettete Regeln unmoegliche Tupel gehoeren nicht zum Ziel
                if checker is not None and not checker.is_feasible(partial):
                    continue
            
            # Tuple speichern: (Kategorien..., Werte...)
            tuple_key = cat_subset + value_tuple
            goal.add(tuple_key)
    
    return goal


def _extract_covered_tuples(
    testcase: Dict[str, str], 
    cat_names: List[str], 
    t: int
) -> Set[Tuple]:
    """Extrahiert alle t-Tupel, die von diesem Testfall abgedeckt werden."""
    covered = set()
    
    for cat_subset in combinations(cat_names, t):
        checkpoint()  # BUG B-03: Zeitbudget
        # Baue Tuple aus Testfall
        value_tuple = tuple(testcase[cat] for cat in cat_subset)
        tuple_key = cat_subset + value_tuple
        covered.add(tuple_key)
    
    return covered


def _candidates(categories, cat_names, rule_engine, rng=None) -> List[Dict[str, str]]:
    """Kandidaten fuer den Greedy: alle gueltigen Testfaelle (kleine Modelle) oder eine
    reproduzierbare Stichprobe (grosse Modelle); Abhaengigkeiten bereits angewendet."""
    if _is_large_space(categories):
        raw = _generate_candidate_sample(categories, cat_names, rule_engine, sample_size=1000, rng=rng)
    else:
        raw = [{cat: val for cat, val in zip(cat_names, vals)}
               for vals in product(*[categories[cat] for cat in cat_names])]
    result = []
    for tc in raw:
        checkpoint()  # BUG B-03: Zeitbudget
        if rule_engine is not None and not rule_engine.is_combination_valid(tc):
            continue
        done = _finalize(tc, rule_engine)
        if done is not None:
            result.append(done)
    return result


def _find_best_testcase(
    cat_names: List[str], 
    t: int, 
    uncovered_tuples: Set[Tuple], 
    candidates: List[Dict[str, str]],
) -> Optional[Dict[str, str]]:
    """Kandidat mit dem groessten Abdeckungsgewinn; None, wenn keiner etwas beitraegt."""
    best_tc = None
    best_gain = 0
    for tc in candidates:
        checkpoint()  # BUG B-03: Zeitbudget
        gain = len(_extract_covered_tuples(tc, cat_names, t) & uncovered_tuples)
        if gain > best_gain:
            best_gain = gain
            best_tc = tc
    return best_tc


def _is_large_space(categories: Dict[str, List[str]]) -> bool:
    """Prüft ob Suchraum zu groß für vollständige Enumeration ist."""
    size = 1
    for vals in categories.values():
        checkpoint()  # BUG B-03: Zeitbudget
        size *= len(vals)
        if size > 10000:
            return True
    return False


def _generate_candidate_sample(
    categories: Dict[str, List[str]], 
    cat_names: List[str], 
    rule_engine, 
    sample_size: int,
    rng=None,
) -> List[Dict[str, str]]:
    """Generiert Sample von Kandidaten für große Suchräume."""
    import random

    rng = rng or random.Random(4711)  # reproduzierbar: gleiche Eingabe, gleiche Testfaelle
    candidates = []
    max_attempts = sample_size * 5
    attempt = 0
    
    while len(candidates) < sample_size and attempt < max_attempts:
        checkpoint()  # BUG B-03: Zeitbudget
        attempt += 1
        
        # Random Assignment
        tc = {cat: rng.choice(categories[cat]) for cat in cat_names}
        
        # Constraint-Check
        if rule_engine is not None:
            if not rule_engine.is_combination_valid(tc):
                continue
        
        candidates.append(tc)
    
    return candidates


def _find_valid_alternative(
    tc: Dict[str, str], 
    categories: Dict[str, List[str]], 
    cat_names: List[str], 
    rule_engine
) -> Optional[Dict[str, str]]:
    """Sucht gültige Alternative für ungültigen Testfall."""
    # Variiere jede Kategorie einzeln
    for cat_vary in cat_names:
        checkpoint()  # BUG B-03: Zeitbudget
        original_val = tc[cat_vary]
        for alt_val in categories[cat_vary]:
            checkpoint()  # BUG B-03: Zeitbudget
            if alt_val == original_val:
                continue
            
            tc_new = dict(tc)
            tc_new[cat_vary] = alt_val
            
            if rule_engine.is_combination_valid(tc_new):
                return tc_new
    
    # Keine gültige Alternative gefunden
    return None
