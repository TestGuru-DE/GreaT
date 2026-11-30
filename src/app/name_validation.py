"""BUG A-02: Gemeinsame Pruefung fuer Namen (Projekte, Kategorien, Seed-Saetze).

Namen landen in Kopf-/Kommentarzeilen und Bezeichnern von Exporten (pytest,
Robot, Gherkin, Markdown, CSV). Zeilenumbrueche und Steuerzeichen sind dort
gefaehrlich (Code-Injection) und fachlich nie sinnvoll. Werte (Testdaten) sind
davon ausgenommen und duerfen weiterhin Zeilenumbrueche enthalten.
"""
from __future__ import annotations

import re
from typing import Optional

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f\x85  ]")

CONTROL_CHARS_MESSAGE = "Name darf keine Zeilenumbrueche, Tabulatoren oder Steuerzeichen enthalten."


def reject_control_chars(value: Optional[str]) -> Optional[str]:
    """Wirft ValueError, wenn der Name Steuer- oder Zeilentrennzeichen enthaelt."""
    if value is not None and _CONTROL_CHARS_RE.search(value):
        raise ValueError(CONTROL_CHARS_MESSAGE)
    return value



MAX_EXPRESSION_NODES = 5000
MAX_EXPRESSION_DEPTH = 40


def check_expression_size(expr):
    """Begrenzt Groesse und Tiefe von Constraint-Ausdruecken (Schutz vor YAML-/JSON-Aufblaehung)."""
    stack = [(expr, 1)]
    nodes = 0
    while stack:
        node, depth = stack.pop()
        nodes += 1
        if nodes > MAX_EXPRESSION_NODES or depth > MAX_EXPRESSION_DEPTH:
            raise ValueError(
                f"Ausdruck zu gross (hoechstens {MAX_EXPRESSION_NODES} Elemente, Tiefe {MAX_EXPRESSION_DEPTH})")
        if isinstance(node, dict):
            stack.extend((v, depth + 1) for v in node.values())
        elif isinstance(node, (list, tuple)):
            stack.extend((v, depth + 1) for v in node)
    return expr



def find_project_by_name(db, name: str, exclude_id=None):
    """Projekt mit gleichem Namen ohne Gross-/Kleinschreibung, auch fuer Umlaute (casefold in Python;
    SQLite-lower() kennt nur ASCII)."""
    from app import models
    key = (name or "").strip().casefold()
    for pid, pname in db.query(models.Project.id, models.Project.name).all():
        if pid != exclude_id and (pname or "").strip().casefold() == key:
            return db.get(models.Project, pid)
    return None
