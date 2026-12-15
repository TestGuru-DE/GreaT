import itertools
from .budget import checkpoint  # BUG B-03
from .utils import dedupe as deduplicate_testcases, finalize




def _finalize_if_valid(rule_engine, candidate: dict):
    """Wendet Dependencies an und verwirft danach ungültige Kombinationen."""
    return finalize(candidate, rule_engine)


def _find_valid_testcase_for_value(categories: dict, keys: list[str], rule_engine, target_key: str, target_value: str):
    """Findet deterministisch den ersten final gültigen Testfall für einen Zielwert."""
    for combo in itertools.product(*[categories[k] for k in keys]):
        checkpoint()  # BUG B-03: Zeitbudget
        raw_candidate = {k: v for k, v in zip(keys, combo)}
        candidate = _finalize_if_valid(rule_engine, raw_candidate)
        if candidate is None:
            continue
        if candidate.get(target_key) == target_value:
            return candidate
    return None


def generate(categories: dict, rule_engine=None) -> list[dict]:
    """
    Each Choice nach ISTQB v4: jeder Wert jeder Kategorie mindestens einmal.

    REQ-3040: Optional rule_engine für constraint-aware Generierung.
    """
    # Leere Kategorie: kein vollstaendiger Testfall moeglich (wie T-Wise und Pairwise)
    if not categories or any(len(v) == 0 for v in categories.values()):
        return []

    keys = list(categories.keys())

    # REQ-3040: Wenn keine Regeln, nutze alte Logik (performanter)
    if rule_engine is None:
        max_len = max(len(v) for v in categories.values())
        testcases = []
        for i in range(max_len):
            checkpoint()  # BUG B-03: Zeitbudget
            tc = {}
            for k in keys:
                checkpoint()  # BUG B-03: Zeitbudget
                vals = categories[k]
                tc[k] = vals[i % len(vals)]
            testcases.append(tc)
        return deduplicate_testcases(testcases)

    covered_values = {k: set() for k in keys}
    testcases = []
    max_len = max(len(v) for v in categories.values())

    for i in range(max_len * 2):
        checkpoint()  # BUG B-03: Zeitbudget
        raw_tc = {}

        # Wähle Werte: priorisiere noch nicht abgedeckte Werte
        for k in keys:
            checkpoint()  # BUG B-03: Zeitbudget
            vals = categories[k]
            uncovered = [v for v in vals if v not in covered_values[k]]
            if uncovered:
                raw_tc[k] = uncovered[i % len(uncovered)]
            else:
                raw_tc[k] = vals[i % len(vals)]

        tc = _finalize_if_valid(rule_engine, raw_tc)

        if tc is None:
            valid_found = False

            # Strategie: Variiere jede Kategorie einzeln
            for k_vary in keys:
                checkpoint()  # BUG B-03: Zeitbudget
                vals_vary = categories[k_vary]
                original_val = raw_tc[k_vary]
                for alt_val in vals_vary:
                    checkpoint()  # BUG B-03: Zeitbudget
                    if alt_val == original_val:
                        continue
                    candidate_raw = dict(raw_tc)
                    candidate_raw[k_vary] = alt_val
                    candidate = _finalize_if_valid(rule_engine, candidate_raw)
                    if candidate is not None:
                        tc = candidate
                        valid_found = True
                        break
                if valid_found:
                    break

            if not valid_found:
                for combo in itertools.product(*[categories[k] for k in keys]):
                    checkpoint()  # BUG B-03: Zeitbudget
                    candidate_raw = {k: v for k, v in zip(keys, combo)}
                    candidate = _finalize_if_valid(rule_engine, candidate_raw)
                    if candidate is not None:
                        tc = candidate
                        valid_found = True
                        break

            if not valid_found:
                continue

        for k in keys:
            checkpoint()  # BUG B-03: Zeitbudget
            covered_values[k].add(tc[k])

        testcases.append(tc)

        if all(len(covered_values[k]) == len(categories[k]) for k in keys):
            break

    # Finale Coverage-Ergänzung: fehlende, aber final regelkonforme Werte gezielt nachziehen
    for k in keys:
        checkpoint()  # BUG B-03: Zeitbudget
        for value in categories[k]:
            checkpoint()  # BUG B-03: Zeitbudget
            if value in covered_values[k]:
                continue
            candidate = _find_valid_testcase_for_value(categories, keys, rule_engine, k, value)
            if candidate is None:
                continue
            testcases.append(candidate)
            for key in keys:
                checkpoint()  # BUG B-03: Zeitbudget
                covered_values[key].add(candidate[key])

    return deduplicate_testcases(testcases)
