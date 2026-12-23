"""Orakel-Regeln: Ergebniskategorien der Testfaelle aus Regeln fuellen.

Eine Orakel-Regel lautet „WENN Bedingung ueber Eingaben DANN Ergebniskategorie = Wert“.
Die Bedingung ist ein AST wie bei den logischen Constraints (ADR-020); ohne Bedingung
gilt die Regel immer (Sonst-Regel). Je Testfall und Ergebniskategorie gewinnt die erste
passende Regel in der Reihenfolge der Liste.

Herkunft je Ergebniszelle (TestCaseValue.source):
- "oracle": aus einer Regel gesetzt; wird beim Neuberechnen aktualisiert oder geleert
- "manual": von Hand eingetragen; wird nie ueberschrieben
- None: leer oder aus aelteren Mechanismen (z. B. Abhaengigkeitsregel); eine passende
  Orakel-Regel darf den Wert setzen, ohne passende Regel bleibt er stehen
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from . import models, value_references
from .constraints.ast_parser import MAX_LEAF_NODES, count_leaf_nodes, validate_expression
from .constraints.evaluator_3vl import evaluate_3vl
from .constraints.references import invalid_references, iter_references
from .hierarchy import ValueTree

SOURCE_ORACLE = "oracle"
SOURCE_MANUAL = "manual"


def rule_condition(rule: models.OracleRule) -> Optional[dict]:
    """Gespeicherte Bedingung als dict (None = gilt immer)."""
    if not rule.condition_json:
        return None
    try:
        cond = json.loads(rule.condition_json)
    except ValueError:
        return None
    return cond if isinstance(cond, dict) else None


def condition_errors(db: Session, project_id: int, condition: Optional[dict]) -> List[str]:
    """Fehler einer Bedingung (leer = gueltig). Bedingungen duerfen nur Eingaben pruefen."""
    if condition is None:
        return []
    errors = validate_expression(condition, depth=0)
    if errors:
        return errors
    leaves = count_leaf_nodes(condition)
    if leaves > MAX_LEAF_NODES:
        return [f"Zu viele atomare Vergleiche: {leaves} (max {MAX_LEAF_NODES})"]
    errors = invalid_references(db, project_id, condition)
    if errors:
        return errors
    result_ids = {
        c.id for c in db.query(models.Category.id).filter(
            models.Category.project_id == project_id, models.Category.is_result.is_(True))
    }
    if any(cid in result_ids for cid, _ in iter_references(condition)):
        return ["Die Bedingung darf nur Eingabekategorien pruefen, keine Ergebniskategorien."]
    return []


def rules_referencing(db: Session, project_id: int, category_id: Optional[int] = None,
                      value_ids: Optional[List[int]] = None) -> List[models.OracleRule]:
    """Gueltige Orakel-Regeln, deren Bedingung die Kategorie oder einen der Werte nennt."""
    wanted = set(value_ids or [])
    hits = []
    for rule in db.query(models.OracleRule).filter(
            models.OracleRule.project_id == project_id, models.OracleRule.is_valid.is_(True)):
        for cid, vids in iter_references(rule_condition(rule) or {}):
            if (category_id is not None and cid == category_id) or wanted.intersection(vids):
                hits.append(rule)
                break
    return hits


def invalidate_referencing(db: Session, project_id: int, category_id: Optional[int] = None,
                           value_ids: Optional[List[int]] = None) -> List[str]:
    """Regeln, deren Bedingung auf Geloeschtes verweist, als ungueltig markieren; liefert ihre Namen."""
    affected = rules_referencing(db, project_id, category_id=category_id, value_ids=value_ids)
    for rule in affected:
        rule.is_valid = False
    return [r.name for r in affected]


@dataclass
class ApplyStats:
    filled: int = 0
    cleared: int = 0
    manual_kept: int = 0
    testcases: int = 0


class _Evaluator:
    """Bereitet Regeln, Wertzuordnung und Hierarchie eines Projekts einmal vor."""

    def __init__(self, db: Session, project_id: int):
        categories = db.query(models.Category).filter(models.Category.project_id == project_id).all()
        self.result_ids = {c.id for c in categories if c.is_result}
        self.category_names = {c.id: c.name for c in categories}
        cat_ids = [c.id for c in categories]
        self.value_ids: Dict[Tuple[int, str], int] = {}
        if cat_ids:
            for v in db.query(models.Value).filter(models.Value.category_id.in_(cat_ids)):
                self.value_ids.setdefault((v.category_id, v.value), v.id)
        tree = ValueTree(db, project_id)
        self.rules: Dict[int, List[Tuple[models.OracleRule, Optional[dict]]]] = {}
        for rule in (db.query(models.OracleRule)
                     .filter(models.OracleRule.project_id == project_id,
                             models.OracleRule.is_valid.is_(True))
                     .order_by(models.OracleRule.order_index, models.OracleRule.id)):
            if rule.result_category_id not in self.result_ids:
                continue
            cond = rule_condition(rule)
            if rule.condition_json and cond is None:
                continue  # unlesbare Bedingung: Regel nicht anwenden
            if cond is not None and tree.has_hierarchy:
                cond = tree.expand_expression(cond)
            self.rules.setdefault(rule.result_category_id, []).append((rule, cond))

    def assignment(self, rows: List[models.TestCaseValue]) -> Dict[int, int]:
        out: Dict[int, int] = {}
        for row in rows:
            if row.category_id is None or row.category_id in self.result_ids:
                continue
            vid = self.value_ids.get((row.category_id, row.value))
            if vid is not None:
                out[row.category_id] = vid
        return out

    def match(self, result_category_id: int, assignment: Dict[int, int]) -> Optional[models.OracleRule]:
        for rule, cond in self.rules.get(result_category_id, []):
            if cond is None or evaluate_3vl(cond, assignment) is True:
                return rule
        return None


def apply_to_generation(db: Session, generation: models.Generation) -> ApplyStats:
    """Ergebniszellen aller Testfaelle einer Generierung aus den Orakel-Regeln berechnen.

    Nur Werte, die eine Orakel-Regel gesetzt hat, werden neu berechnet. Alle anderen nicht leeren
    Werte bleiben unveraendert: von Hand eingetragene, aus aelteren Versionen oder Datensicherungen
    ohne Herkunft und aus klassischen Abhaengigkeitsregeln. Generierungen aus der
    Entscheidungstabelle haben eigene Wirkungen und werden nicht angefasst.
    """
    stats = ApplyStats()
    if generation.strategy == "decision_table":
        return stats
    ev = _Evaluator(db, generation.project_id)
    if not ev.result_ids:
        return stats
    testcases = db.query(models.TestCase).filter(models.TestCase.generation_id == generation.id).all()
    for tc in testcases:
        stats.testcases += 1
        rows = list(tc.values)
        assignment = ev.assignment(rows)
        by_cat = {r.category_id: r for r in rows if r.category_id in ev.result_ids}
        for cid in sorted(ev.result_ids):
            row = by_cat.get(cid)
            if row is not None and (row.value or "").strip() and row.source != SOURCE_ORACLE:
                stats.manual_kept += 1
                continue
            rule = ev.match(cid, assignment)
            if rule is not None:
                if row is None:
                    row = models.TestCaseValue(testcase_id=tc.id, category_id=cid,
                                               category_name=ev.category_names[cid], value="")
                    db.add(row)
                    tc.values.append(row)
                if row.value != rule.result_value:
                    row.value_id = None  # neu verknuepfen (Wertreferenzierung)
                row.value = rule.result_value
                row.source = SOURCE_ORACLE
                row.oracle_rule_id = rule.id
                stats.filled += 1
            elif row is not None and row.source == SOURCE_ORACLE:
                row.value = ""
                row.value_id = None
                row.source = None
                row.oracle_rule_id = None
                stats.cleared += 1
    db.flush()
    value_references.link_generations(db, [generation.id])
    return stats


# --- Pruefung: Luecken und Widersprueche (A2) -------------------------------------------------

ISSUE_MISSING = "missing"            # Ergebniszelle leer
ISSUE_CONFLICT = "conflict"          # mehrere Regeln mit Bedingung passen und liefern verschiedene Werte
ISSUE_MANUAL_DIFFERS = "manual_differs"  # Wert nicht aus einer Orakel-Regel weicht von der ersten passenden ab
ISSUE_STALE = "stale"                # Wert aus einer Regel, die Regeln liefern inzwischen etwas anderes


@dataclass
class CheckResult:
    testcases: int = 0
    issues: List[dict] = field(default_factory=list)
    invalid_rules: List[dict] = field(default_factory=list)

    def counts(self) -> Dict[str, int]:
        out = {k: 0 for k in (ISSUE_MISSING, ISSUE_CONFLICT, ISSUE_MANUAL_DIFFERS, ISSUE_STALE)}
        for issue in self.issues:
            out[issue["kind"]] += 1
        return out


def _matching(ev: "_Evaluator", result_category_id: int, assignment: Dict[int, int]):
    return [rule for rule, cond in ev.rules.get(result_category_id, [])
            if cond is None or evaluate_3vl(cond, assignment) is True]


def check_generation(db: Session, generation: models.Generation) -> CheckResult:
    """Ergebniszellen einer Generierung gegen die Orakel-Regeln pruefen, ohne etwas zu aendern.

    Eine Regel ohne Bedingung ("sonst") passt immer und zaehlt deshalb nicht als Widerspruch.
    """
    result = CheckResult()
    result.invalid_rules = [
        {"id": r.id, "name": r.name}
        for r in (db.query(models.OracleRule)
                  .filter(models.OracleRule.project_id == generation.project_id,
                          models.OracleRule.is_valid.is_(False))
                  .order_by(models.OracleRule.order_index, models.OracleRule.id))
    ]
    ev = _Evaluator(db, generation.project_id)
    if not ev.result_ids:
        return result
    testcases = (db.query(models.TestCase)
                 .filter(models.TestCase.generation_id == generation.id)
                 .order_by(models.TestCase.id).all())
    for tc in testcases:
        result.testcases += 1
        rows = list(tc.values)
        assignment = ev.assignment(rows)
        by_cat = {r.category_id: r for r in rows if r.category_id in ev.result_ids}
        for cid in sorted(ev.result_ids):
            row = by_cat.get(cid)
            value = (row.value or "").strip() if row is not None else ""
            source = row.source if row is not None and value else None
            matching = _matching(ev, cid, assignment)
            first = matching[0] if matching else None

            def issue(kind: str, rules=()) -> None:
                result.issues.append({
                    "testcase_id": tc.id, "testcase_name": tc.name,
                    "category_id": cid, "category_name": ev.category_names[cid],
                    "kind": kind, "value": value,
                    "rules": [{"id": r.id, "name": r.name, "value": r.result_value} for r in rules],
                })

            if not value:
                issue(ISSUE_MISSING, [first] if first else [])
            conditional = [r for r in matching if r.condition_json]
            if len({r.result_value.strip() for r in conditional}) > 1:
                issue(ISSUE_CONFLICT, conditional)
            if value and first is not None and value != first.result_value.strip():
                if source == SOURCE_ORACLE:
                    issue(ISSUE_STALE, [first])
                else:
                    issue(ISSUE_MANUAL_DIFFERS, [first])
            elif value and first is None and source == SOURCE_ORACLE:
                issue(ISSUE_STALE)
    return result
