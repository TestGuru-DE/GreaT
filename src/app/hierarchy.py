"""Hierarchische Klassen (Verfeinerung): kombiniert werden nur Blattklassen.

Ein Wert mit Unterklassen (Value.parent_value_id zeigt auf ihn) ist ein Oberwert. Nach der
Klassifikationsbaummethode wird er nicht selbst kombiniert, sondern steht fuer "irgendeine
seiner Blattklassen" (auch ueber mehrere Ebenen). Daraus folgt:

- Generierung: nur Blattklassen (load_categories_values u. a. lassen Oberwerte weg).
- Default auf einem Oberwert: die Blattklasse darunter mit dem hoechsten Risikogewicht, bei
  Gleichstand die erste (mit Hinweis); Fehlerwerte nur, wenn es keine gueltige gibt.
- Fehlerwert: eine Blattklasse ist Fehlerwert, wenn sie selbst oder ein Oberwert ungueltig ist.
- Risiko: eine Blattklasse erhaelt das hoehere Gewicht von ihr selbst und allen ihren
  Oberwerten (ein hohes Risiko am Oberwert geht nicht verloren).
- Klassische Regeln: Oberwert im Wenn-Teil = je Blattklasse eine Regel; Verboten gilt fuer jede
  Blattklasse; Abhaengig mit Oberwert im Dann-Teil = "dann eine seiner Blattklassen"
  (Kombinieren); Kombinieren mit Oberwert in der Liste = alle seine Blattklassen erlaubt.
- Constraints: "= Oberwert" -> "IN Blattklassen", "!= Oberwert" -> "NOT IN Blattklassen";
  in IN/NOT IN wird der Oberwert durch seine Blattklassen ersetzt.
"""
from __future__ import annotations

import json
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from . import models


class ValueTree:
    """Wertebaeume eines Projekts (Eingangs- und Ergebnis-Kategorien)."""

    def __init__(self, db: Session, project_id: int):
        rows = (
            db.query(models.Value, models.Category.name)
            .join(models.Category, models.Category.id == models.Value.category_id)
            .filter(models.Category.project_id == project_id)
            .order_by(models.Category.order_index, models.Category.id, models.Value.order_index, models.Value.id)
            .all()
        )
        self.values: Dict[int, models.Value] = {}
        self.cat_of: Dict[int, str] = {}
        self.id_by_name: Dict[Tuple[str, str], int] = {}
        for value, cat_name in rows:
            self.values[value.id] = value
            self.cat_of[value.id] = cat_name
            self.id_by_name.setdefault((cat_name, value.value), value.id)
        self.children: Dict[int, List[int]] = defaultdict(list)
        for vid, value in self.values.items():
            parent = value.parent_value_id
            # nur Verfeinerungen innerhalb derselben Kategorie zaehlen
            if parent in self.values and self.values[parent].category_id == value.category_id and parent != vid:
                self.children[parent].append(vid)

    # -- Grundlagen ----------------------------------------------------------

    @property
    def has_hierarchy(self) -> bool:
        return bool(self.children)

    def is_parent(self, vid: int) -> bool:
        return vid in self.children

    def leaves(self, vid: int) -> List[int]:
        """Blattklassen unter vid in Tabellenreihenfolge (vid selbst, wenn es keine hat)."""
        result: List[int] = []
        seen: set = set()

        def walk(node: int) -> None:
            if node in seen:  # Schutz vor Zyklen in fehlerhaften Daten
                return
            seen.add(node)
            kids = self.children.get(node)
            if not kids:
                result.append(node)
                return
            for kid in kids:
                walk(kid)

        walk(vid)
        return result

    def ancestors(self, vid: int) -> List[int]:
        result, seen = [], {vid}
        parent = self.values[vid].parent_value_id if vid in self.values else None
        while parent in self.values and parent not in seen:
            result.append(parent)
            seen.add(parent)
            parent = self.values[parent].parent_value_id
        return result

    def risk(self, vid: int) -> int:
        """Wirksames Risikogewicht: Maximum aus eigenem Gewicht und dem aller Oberwerte."""
        return max((self.values[v].risk_weight or 1) for v in [vid, *self.ancestors(vid)] if v in self.values)

    def is_error(self, vid: int) -> bool:
        """Fehlerwert, wenn der Wert selbst oder einer seiner Oberwerte ungueltig ist."""
        return any(not self.values[v].allowed for v in [vid, *self.ancestors(vid)] if v in self.values)

    # -- Namen ---------------------------------------------------------------

    def leaf_names(self, category: str, value: str) -> List[str]:
        """Blattklassen-Namen eines Werts (unbekannte Werte bleiben unveraendert)."""
        vid = self.id_by_name.get((category, value))
        if vid is None:
            return [value]
        return [self.values[v].value for v in self.leaves(vid)]

    def default_leaf(self, category: str, value: str) -> Optional[str]:
        """Default auf einem Oberwert: gueltige Blattklasse mit dem hoechsten Risiko (erste bei
        Gleichstand); gibt es keine gueltige, die erste Blattklasse."""
        vid = self.id_by_name.get((category, value))
        if vid is None or not self.is_parent(vid):
            return value
        leaves = self.leaves(vid)
        valid = [v for v in leaves if not self.is_error(v)] or leaves
        best = max(valid, key=lambda v: (self.risk(v), -valid.index(v)))
        return self.values[best].value

    # -- Regeln und Constraints ---------------------------------------------

    def expand_expression(self, expr):
        """Constraint-AST mit Oberwerten auf Blattklassen umschreiben (rekursiv, Kopie)."""
        if isinstance(expr, list):
            return [self.expand_expression(e) for e in expr]
        if not isinstance(expr, dict):
            return expr
        op = expr.get("op")
        if op in ("eq", "ne") and self.is_parent(expr.get("value_id")):
            return {"op": "in" if op == "eq" else "not_in", "category_id": expr.get("category_id"),
                    "value_ids": self.leaves(expr["value_id"])}
        if op in ("in", "not_in") and any(self.is_parent(v) for v in expr.get("value_ids") or []):
            ids: List[int] = []
            for v in expr.get("value_ids") or []:
                for leaf in (self.leaves(v) if self.is_parent(v) else [v]):
                    if leaf not in ids:
                        ids.append(leaf)
            return {**expr, "value_ids": ids}
        return {k: self.expand_expression(v) for k, v in expr.items()}

    def engine_rules(self, rule, if_name: str, then_name: str) -> list:
        """Klassische Regel (models.Rule) als Regeln der Regel-Engine, Oberwerte aufgeloest."""
        from core.rules.rule_engine import CombineRule, DependencyRule, ForbiddenRule

        if_leaves = self.leaf_names(if_name, rule.if_value)
        out: list = []
        if rule.type == "exclude":
            for iv in if_leaves:
                for tv in self.leaf_names(then_name, rule.then_value):
                    out.append(ForbiddenRule(if_name, iv, then_name, tv))
        elif rule.type == "dependency":
            then_leaves = self.leaf_names(then_name, rule.then_value)
            for iv in if_leaves:
                if len(then_leaves) == 1:
                    out.append(DependencyRule(if_name, iv, then_name, then_leaves[0]))
                else:  # "dann eine seiner Blattklassen"
                    out.append(CombineRule(if_name, iv, then_name, then_leaves))
        elif rule.type == "combine":
            try:
                allowed = json.loads(rule.then_values_json or "[]")
            except (TypeError, ValueError):
                allowed = []
            if not allowed:
                return []
            expanded: List[str] = []
            for value in allowed:
                for leaf in self.leaf_names(then_name, value):
                    if leaf not in expanded:
                        expanded.append(leaf)
            for iv in if_leaves:
                out.append(CombineRule(if_name, iv, then_name, expanded))
        return out

    def matches(self, category: str, rule_value: str, value: Optional[str]) -> bool:
        """Trifft ein (Blatt-)Wert die Angabe einer Regel (Oberwert = eine seiner Blattklassen)?"""
        return value is not None and value in self.leaf_names(category, rule_value)


def parent_value_ids(db: Session, project_id: int) -> set:
    """IDs der Werte mit Unterklassen (Oberwerte) im Projekt."""
    tree = ValueTree(db, project_id)
    return set(tree.children)
