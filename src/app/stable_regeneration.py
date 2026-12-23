"""Stabile Neugenerierung: eine neue Generierung auf Basis einer bestehenden.

Die Testfaelle der Basis bleiben erhalten und behalten ihre Namen (TC-IDs). Sie werden auf das
aktuelle Modell abgebildet:

- umbenannte Werte werden mitgefuehrt (ueber den Modellstand der Basis),
- fehlende Werte (Wert entfernt, Kategorie neu) und Werte, die eine Regel jetzt verbietet, werden
  ersetzt ("repariert"); laesst sich ein Testfall nicht reparieren, entfaellt er,
- danach ergaenzt G.R.E.A.T. nur die Testfaelle, die fuer die Abdeckung der Strategie noch fehlen.

Jeder Testfall erhaelt einen Status: unveraendert, geaendert (mit den Aenderungen) oder neu.
Entfallene Testfaelle stehen mit Grund an der neuen Generierung.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy.orm import Session

from . import generation_snapshot, models, value_references

UNCHANGED, CHANGED, NEW = "unchanged", "changed", "new"

# Gruende fuer Aenderungen und Wegfall
R_RENAMED = "renamed"                # Wert umbenannt
R_VALUE_REMOVED = "value_removed"    # Wert entfernt, ersetzt
R_CATEGORY_NEW = "category_new"      # neue Kategorie, Wert ergaenzt
R_CATEGORY_REMOVED = "category_removed"  # Kategorie entfernt
R_RULE = "rule"                      # Regel verbietet die alte Kombination, Wert ersetzt
R_NOT_REPAIRABLE = "not_repairable"  # kein gueltiger Testfall moeglich
R_DUPLICATE = "duplicate"            # nach der Abbildung gleich wie ein anderer Testfall


@dataclass
class Mapped:
    name: str
    old_tc: models.TestCase
    assignment: Dict[str, str]
    changes: List[dict] = field(default_factory=list)


def _http(status: int, code: str, detail: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "detail": detail})


def _params(base: models.Generation) -> dict:
    try:
        params = json.loads(base.params_json) if base.params_json else {}
    except ValueError:
        params = {}
    if not isinstance(params, dict):
        params = {}
    return {
        "strategy": params.get("strategy") or base.strategy,
        "t_strength": params.get("t_strength") or base.t_strength or 2,
        "apply_rules": params.get("apply_rules", True),
        "single_error": bool(params.get("single_error", base.single_error)),
        "limit": params.get("limit"),
    }


def _value_mapper(base: models.Generation, current: dict):
    """Funktion (category_id, alter Wert) -> aktueller Wert oder None (Wert entfernt)."""
    cur_values = {c["id"]: {v["id"]: v["value"] for v in c["values"]} for c in current["categories"]}
    old = generation_snapshot.stored(base)
    old_ids: Dict[Tuple[int, str], int] = {}
    if old:
        for c in old.get("categories", []):
            for v in c["values"]:
                old_ids.setdefault((c["id"], v["value"]), v["id"])

    def mapped(category_id: int, value: str) -> Optional[str]:
        values = cur_values.get(category_id, {})
        vid = old_ids.get((category_id, value))
        if vid is not None and vid in values:
            return values[vid]
        return value if value in values.values() else None

    return mapped


def _next_names(old_names: List[str], count: int) -> List[str]:
    """Namen fuer neue Testfaelle: Nummerierung der Basis fortsetzen (TC_7, TC_8, ...)."""
    pattern = re.compile(r"^(.*?)(\d+)$")
    taken = set(old_names)
    prefixes: Dict[str, int] = {}
    for n in old_names:
        m = pattern.match(n)
        if m:
            prefixes[m.group(1)] = max(prefixes.get(m.group(1), 0), int(m.group(2)))
    prefix, start = ("TC_", 0)
    if prefixes:
        prefix = max(prefixes, key=lambda p: sum(1 for n in old_names if pattern.match(n)
                                                  and pattern.match(n).group(1) == p))
        start = prefixes[prefix]
    out: List[str] = []
    number = start
    while len(out) < count:
        number += 1
        name = f"{prefix}{number}"
        if name not in taken:
            out.append(name)
            taken.add(name)
    return out


def regenerate(db: Session, base: models.Generation, user_id: Optional[int], deadline: float) -> dict:
    """Legt die neue Generierung an (ohne Commit) und liefert Zahlen und Hinweise."""
    from combinatorics.supplement import strength_for, supplement_coverage
    from combinatorics.seed_generation import _choose_fill_value
    from .routers.api_generate import build_rule_engine_with_report
    from .services import load_categories_values, load_error_values_by_category
    from .single_error import split_errors
    from .oracle import apply_to_generation
    from .routers.api_projects import _generation_display_name

    if base.strategy == "decision_table":
        raise _http(422, "regenerate_not_supported",
                    "Generierungen aus der Entscheidungstabelle werden in der Entscheidungstabelle neu erzeugt.")
    params = _params(base)
    pid = base.project_id
    catmap = load_categories_values(db, pid)
    if not catmap or any(len(v) == 0 for v in catmap.values()):
        raise _http(400, "model_incomplete", "Projekt muss Kategorien und Werte enthalten.")
    try:
        strength = strength_for(params["strategy"], int(params["t_strength"]), len(catmap))
    except ValueError as e:
        raise _http(422, "invalid_strategy", str(e)) from e

    warnings: List[str] = []
    engine = None
    if params["apply_rules"]:
        engine, skipped = build_rule_engine_with_report(db, pid)
        warnings.extend(skipped)

    def valid(assignment: Dict[str, str]) -> bool:
        return engine is None or engine.is_combination_valid(assignment)

    current = generation_snapshot.build(db, pid)
    to_current = _value_mapper(base, current)
    cats = (db.query(models.Category).filter(models.Category.project_id == pid)
            .order_by(models.Category.order_index, models.Category.id).all())
    inputs = [c for c in cats if not c.is_result and c.name in catmap]
    input_ids = {c.id for c in inputs}
    results = [c for c in cats if c.is_result]
    known_ids = input_ids | {c.id for c in results}

    old_tcs = (db.query(models.TestCase).filter(models.TestCase.generation_id == base.id)
               .order_by(models.TestCase.id).all())
    kept: List[Mapped] = []
    removed: List[dict] = []
    seen: Dict[Tuple, str] = {}

    for tc in old_tcs:
        rows = {r.category_id: r for r in tc.values if r.category_id is not None}
        old_values = {r.category_name or "": r.value for r in tc.values}
        changes: List[dict] = []
        wanted: Dict[str, Optional[str]] = {}
        reasons: Dict[str, str] = {}
        for c in inputs:
            row = rows.get(c.id)
            if row is None or not row.value:
                wanted[c.name], reasons[c.name] = None, R_CATEGORY_NEW
                continue
            value = to_current(c.id, row.value)
            if value is None or value not in catmap[c.name]:
                wanted[c.name], reasons[c.name] = None, R_VALUE_REMOVED
            else:
                wanted[c.name] = value
                if value != row.value:
                    reasons[c.name] = R_RENAMED
        for r in tc.values:
            if (r.category_id is None or r.category_id not in known_ids) and r.value:
                changes.append({"category": r.category_name or "", "old": r.value, "new": None,
                                "reason": R_CATEGORY_REMOVED})

        # Reparatur: alte Werte der Reihe nach uebernehmen, solange die Regeln das erlauben
        assignment: Dict[str, Optional[str]] = {}
        for c in inputs:
            value = wanted[c.name]
            if value is not None and not valid({**{k: v for k, v in assignment.items() if v}, c.name: value}):
                value, reasons[c.name] = None, R_RULE
            assignment[c.name] = value
        partial = {k: v for k, v in assignment.items() if v is not None}
        for c in inputs:
            if assignment[c.name] is None:
                partial[c.name] = _choose_fill_value(c.name, partial, catmap, engine)
        final = engine.apply_dependency_rules(dict(partial)) if engine is not None else partial
        if not valid(final):
            removed.append({"name": tc.name, "values": old_values, "reason": R_NOT_REPAIRABLE})
            continue
        for c in inputs:
            before = rows[c.id].value if c.id in rows else None
            if final[c.name] == (before or None):
                continue
            reason = reasons.get(c.name)
            if reason == R_RENAMED and final[c.name] != wanted[c.name]:
                reason = R_RULE
            changes.append({"category": c.name, "old": before or None, "new": final[c.name],
                            "reason": reason or R_RULE})
        key = tuple(final[c.name] for c in inputs)
        if key in seen:
            removed.append({"name": tc.name, "values": old_values, "reason": R_DUPLICATE, "same_as": seen[key]})
            continue
        seen[key] = tc.name
        kept.append(Mapped(tc.name, tc, final, changes))

    # Ergaenzen: nur fehlende Abdeckung der Strategie
    single_error = params["single_error"]
    error_map: Dict[str, List[str]] = {}
    target = catmap
    if single_error:
        target, error_map = split_errors(catmap, load_error_values_by_category(db, pid))
    added = supplement_coverage([m.assignment for m in kept], target, strength, engine)
    if single_error and error_map:
        present = {(k, v) for m in kept for k, v in m.assignment.items()} | {
            (k, v) for a in added for k, v in a.items()}
        basis = [m.assignment for m in kept] + added
        for cat, errs in error_map.items():
            for err in errs:
                if (cat, err) in present:
                    continue
                for b in basis:
                    candidate = {**b, cat: err}
                    if all(v not in error_map.get(k, []) for k, v in b.items()) and valid(candidate):
                        added.append(candidate)
                        break
                else:
                    warnings.append(f"Fehlerwert '{err}' ({cat}) passt in keinen gueltigen Testfall.")
    added = [{k: v for k, v in a.items() if k != "origin"} for a in added]
    limit = params["limit"]
    if limit is not None and len(kept) + len(added) > limit:
        keep = max(0, limit - len(kept))
        warnings.append(f"Limit {limit}: {len(added) - keep} neue Testfaelle wurden nicht uebernommen; "
                        "die Abdeckung ist daher unvollstaendig.")
        added = added[:keep]

    # Speichern
    new_gen = models.Generation(
        project_id=pid, strategy=params["strategy"], name=f"Neugenerierung: {_generation_display_name(base)}",
        seed_set_id=base.seed_set_id, t_strength=base.t_strength, single_error=bool(base.single_error),
        params_json=base.params_json, created_by=user_id, base_generation_id=base.id,
    )
    generation_snapshot.stamp(db, new_gen)
    db.add(new_gen)
    db.flush()

    def store(name: str, assignment: Dict[str, str], status: str, changes: List[dict],
              origin: Optional[str], old_tc: Optional[models.TestCase]) -> None:
        tc = models.TestCase(generation_id=new_gen.id, name=name, origin=origin, delta_status=status,
                             delta_json=json.dumps(changes, ensure_ascii=False) if changes else None)
        db.add(tc)
        db.flush()
        for c in inputs:
            db.add(models.TestCaseValue(testcase_id=tc.id, category_id=c.id, category_name=c.name,
                                        value=assignment[c.name]))
        old_results = {r.category_id: r for r in old_tc.values} if old_tc is not None else {}
        # Erwartete Ergebnisse nur uebernehmen, wenn sich die Eingaben nicht inhaltlich geaendert haben
        same_inputs = old_tc is not None and all(ch["reason"] == R_RENAMED for ch in changes)
        for c in results:
            row = old_results.get(c.id) if same_inputs else None
            db.add(models.TestCaseValue(
                testcase_id=tc.id, category_id=c.id, category_name=c.name,
                value=row.value if row is not None else "",
                source=row.source if row is not None else None,
                oracle_rule_id=row.oracle_rule_id if row is not None else None))

    for m in kept:
        store(m.name, m.assignment, CHANGED if m.changes else UNCHANGED, m.changes, m.old_tc.origin, m.old_tc)
    for name, assignment in zip(_next_names([t.name for t in old_tcs], len(added)), added):
        store(name, assignment, NEW, [], "supplemented", None)

    counts = {
        UNCHANGED: sum(1 for m in kept if not m.changes),
        CHANGED: sum(1 for m in kept if m.changes),
        NEW: len(added),
        "removed": len(removed),
    }
    new_gen.delta_json = json.dumps({"counts": counts, "removed": removed}, ensure_ascii=False)
    db.flush()
    db.refresh(new_gen)
    apply_to_generation(db, new_gen)
    value_references.link_generations(db, [new_gen.id])
    from .routers.api_coverage import store_generation_coverage
    store_generation_coverage(db, new_gen)
    return {"generation_id": new_gen.id, "counts": counts, "warnings": warnings}


def delta(gen: models.Generation) -> Optional[dict]:
    """Gespeichertes Delta einer stabil neu generierten Generierung (Zahlen und entfallene Testfaelle)."""
    if not gen.delta_json:
        return None
    try:
        data = json.loads(gen.delta_json)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None
