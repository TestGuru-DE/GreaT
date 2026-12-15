"""
REQ-6001: AST-Parser und Validator fuer logische Constraints.

ADR-020: JSON-AST-Format
- Operatoren: eq, ne, in, not_in, and, or, not
- Atomare Vergleiche: {op, category_id, value_id} oder {op, category_id, value_ids}
- Boolean-Operatoren: {op: and|or, args: [...]} oder {op: not, arg: {...}}
- Top-Level: {kind: forbid|implies, condition: {...}, consequence?: {...}}
- Max Tiefe: 5, Max 20 atomare Vergleiche
"""
from __future__ import annotations

from typing import Dict, List, Tuple


# Operatoren, die atomare Vergleiche sind (leaf nodes)
COMPARISON_OPS = {"eq", "ne", "in", "not_in"}

# Operatoren, die boolesche Verknuepfungen sind (internal nodes)
BOOLEAN_OPS = {"and", "or"}

# Unary Operator
UNARY_OPS = {"not"}

ALL_OPS = COMPARISON_OPS | BOOLEAN_OPS | UNARY_OPS

MAX_DEPTH = 5
MAX_LEAF_NODES = 20


def validate_ast(ast: dict) -> Tuple[bool, List[str]]:
    """
    Strukturelle Validierung eines Constraint-AST.

    Args:
        ast: Top-Level Constraint-Struktur nach ADR-020

    Returns:
        (is_valid, errors) – errors ist eine Liste von Fehlerbeschreibungen
    """
    errors: List[str] = []

    # 1. Top-Level Struktur pruefen
    if not isinstance(ast, dict):
        return False, ["AST muss ein JSON-Objekt sein"]

    kind = ast.get("kind")
    if kind not in ("forbid", "implies"):
        errors.append(f"Ungueltiger kind '{kind}'. Muss 'forbid' oder 'implies' sein")

    condition = ast.get("condition")
    if condition is None:
        errors.append("Fehlendes 'condition'-Feld")
    elif not isinstance(condition, dict):
        errors.append("'condition' muss ein JSON-Objekt sein")

    consequence = ast.get("consequence")

    # kind-spezifische Pruefung
    if kind == "forbid" and consequence is not None:
        errors.append("'forbid' Constraints duerfen kein 'consequence'-Feld haben")

    if kind == "implies" and consequence is None:
        errors.append("'implies' Constraints brauchen ein 'consequence'-Feld")

    if consequence is not None and not isinstance(consequence, dict):
        errors.append("'consequence' muss ein JSON-Objekt sein")

    # 2. Ausdruck-Validierung (condition und consequence)
    if isinstance(condition, dict):
        cond_errors = validate_expression(condition, depth=0)
        errors.extend(cond_errors)

    if isinstance(consequence, dict):
        cons_errors = validate_expression(consequence, depth=0)
        errors.extend(cons_errors)

    return len(errors) == 0, errors


def validate_expression(expr: dict, depth: int = 0) -> List[str]:
    """
    Validiert einen einzelnen Ausdruck (condition oder consequence).

    Args:
        expr: Ausdruck-Node
        depth: Aktuelle Verschachtelungstiefe

    Returns:
        Liste von Fehlerbeschreibungen (leer wenn gueltig)
    """
    errors: List[str] = []

    if not isinstance(expr, dict):
        errors.append(f"Node muss ein JSON-Objekt sein (Tiefe {depth})")
        return errors

    op = expr.get("op")
    if op is None:
        errors.append(f"Fehlendes 'op'-Feld in Node (Tiefe {depth})")
        return errors

    if op not in ALL_OPS:
        errors.append(f"Ungueltiger Operator '{op}'. Gueltig: {', '.join(sorted(ALL_OPS))}")
        return errors

    # Tiefe pruefen
    if depth > MAX_DEPTH:
        errors.append(f"Maximale Verschachtelungstiefe {MAX_DEPTH} ueberschritten (aktuell {depth})")
        return errors

    # Operator-spezifische Validierung
    if op in COMPARISON_OPS:
        errors.extend(_validate_comparison(expr, op, depth))
    elif op in BOOLEAN_OPS:
        errors.extend(_validate_boolean(expr, op, depth))
    elif op == "not":
        errors.extend(_validate_unary(expr, depth))

    return errors


def _validate_comparison(expr: dict, op: str, depth: int) -> List[str]:
    """Validiert einen atomaren Vergleich (eq, ne, in, not_in)."""
    errors: List[str] = []

    category_id = expr.get("category_id")
    if category_id is None:
        errors.append(f"Vergleich '{op}' braucht 'category_id'")
    elif not isinstance(category_id, int) or category_id <= 0:
        errors.append(f"'category_id' muss eine positive Integer-Zahl sein (ist {category_id!r})")

    if op in ("eq", "ne"):
        value_id = expr.get("value_id")
        if value_id is None:
            errors.append(f"Vergleich '{op}' braucht 'value_id'")
        elif not isinstance(value_id, int) or value_id <= 0:
            errors.append(f"'value_id' muss eine positive Integer-Zahl sein (ist {value_id!r})")
    elif op in ("in", "not_in"):
        value_ids = expr.get("value_ids")
        if value_ids is None:
            errors.append(f"Vergleich '{op}' braucht 'value_ids' (Liste)")
        elif not isinstance(value_ids, list) or len(value_ids) == 0:
            errors.append(f"'value_ids' muss eine nicht-leere Liste sein")
        else:
            for i, vid in enumerate(value_ids):
                if not isinstance(vid, int) or vid <= 0:
                    errors.append(f"'value_ids[{i}]' muss positive Integer sein (ist {vid!r})")

    return errors


def _validate_boolean(expr: dict, op: str, depth: int) -> List[str]:
    """Validiert einen booleschen Operator (and, or)."""
    errors: List[str] = []

    args = expr.get("args")
    if args is None:
        errors.append(f"Operator '{op}' braucht 'args' (Liste von Ausdruecken)")
        return errors

    if not isinstance(args, list) or len(args) < 2:
        errors.append(f"Operator '{op}' braucht mindestens 2 Argumente in 'args'")
        return errors

    for i, arg in enumerate(args):
        arg_errors = validate_expression(arg, depth + 1)
        errors.extend(arg_errors)

    return errors


def _validate_unary(expr: dict, depth: int) -> List[str]:
    """Validiert den unaren Operator 'not'."""
    errors: List[str] = []

    arg = expr.get("arg")
    if arg is None:
        errors.append("Operator 'not' braucht 'arg' (einzelner Ausdruck)")
        return errors

    return validate_expression(arg, depth + 1)


def _children(node: dict) -> List[dict]:
    """Direkte Teilausdruecke eines Knotens (nur Objekte; andere Eintraege zaehlen nicht)."""
    op = node.get("op")
    if op in BOOLEAN_OPS:
        args = node.get("args", [])
        return [a for a in args if isinstance(a, dict)] if isinstance(args, list) else []
    if op == "not":
        arg = node.get("arg")
        return [arg] if isinstance(arg, dict) else []
    return []


def _top_level_parts(ast: dict) -> List[dict]:
    """condition und consequence eines Top-Level-Constraints (nur Objekte)."""
    return [part for part in (ast.get("condition"), ast.get("consequence")) if isinstance(part, dict)]


def count_leaf_nodes(ast: dict) -> int:
    """
    Zaehlt die atomaren Vergleiche (leaf nodes) im AST.

    Iterativ statt rekursiv, damit beliebig tief verschachtelte Eingaben
    keinen RecursionError ausloesen.

    Args:
        ast: Top-Level Constraint-Struktur oder einzelner Ausdruck

    Returns:
        Anzahl der atomaren Vergleichs-Knoten
    """
    if not isinstance(ast, dict):
        return 0
    stack = _top_level_parts(ast) if "kind" in ast else [ast]
    count = 0
    while stack:
        node = stack.pop()
        if node.get("op") in COMPARISON_OPS:
            count += 1
        else:
            stack.extend(_children(node))
    return count


def expression_depth(expr) -> int:
    """Verschachtelungstiefe wie in validate_expression gezaehlt (Blatt = 0, je and/or/not +1).

    Restbefund 9c: Grundlage fuer das Feld "depth" der Validierung; gueltig ist depth <= MAX_DEPTH.
    Iterativ statt rekursiv (kein RecursionError bei sehr tiefen Eingaben).
    """
    if not isinstance(expr, dict):
        return 0
    deepest = 0
    stack = [(expr, 0)]
    while stack:
        node, depth = stack.pop()
        if node.get("op") in BOOLEAN_OPS or node.get("op") == "not":
            depth += 1
            stack.extend((child, depth) for child in _children(node))
        deepest = max(deepest, depth)
    return deepest


def get_depth(ast: dict) -> int:
    """
    Berechnet die maximale Verschachtelungstiefe des AST.

    Args:
        ast: Top-Level Constraint-Struktur oder einzelner Ausdruck

    Returns:
        Maximale Tiefe (0 fuer leaf node); ein Top-Level-Constraint zaehlt eine Ebene mehr
    """
    if not isinstance(ast, dict):
        return 0
    if "kind" in ast:
        parts = _top_level_parts(ast)
        return max((expression_depth(part) + 1 for part in parts), default=0)
    return expression_depth(ast)
