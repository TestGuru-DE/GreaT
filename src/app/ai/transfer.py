"""Uebernahme gepruefter KI-Vorschlaege in ein Projekt, mit Rueckverfolgbarkeit.

Uebernommen werden nur angenommene Vorschlaege:
- aus dem Werte-Lauf Kategorien, Werte und Unterklassen einer Gruppe: Aequivalenzklassen (fachliche
  Kombinationen, wahlweise mit Regeln) oder Grenzwerte (Wertebereiche, eigenes Projekt). Gleichnamige
  Kategorien und Werte des Zielprojekts (ohne Gross/Klein) werden weiterverwendet, nicht doppelt angelegt.
  Ungueltige Werte (bei Grenzwerten: ausserhalb des Bereichs) werden nicht erlaubte Werte; die Herkunft
  von Grenzwerten vermerkt "boundary".
- wahlweise aus einem Regel-Lauf dieses Werte-Laufs Constraints (gleichnamige werden uebersprungen)
  und die Entscheidungstabelle: Ursache/Wirkung setzt den Kategorie-Typ (nur bei "standard"),
  Regelzeilen werden an eine bestehende Tabelle angehaengt, doppelte uebersprungen.

Fuer jedes uebernommene oder wiederverwendete Element entsteht ein AiTrace-Eintrag
(Projektelement -> Analyse, Anforderung, Textstelle). Mit dry_run wird alles berechnet und
zurueckgerollt (Vorschau im Dialog).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models
from ..constraints.ast_parser import validate_ast
from ..models.ai import AiAnalysis, AiRun, AiSuggestion, AiTrace
from ..models.auth import User
from .analysis_run import group_of

DONT_CARE = "-"


def _now():
    return datetime.now(timezone.utc)


def _key(s: str) -> str:
    return (s or "").strip().casefold()


class Transfer:
    """Eine Uebernahme in genau ein Projekt (eine Transaktion)."""

    def __init__(self, db: Session, user: User, analysis: AiAnalysis, run: AiRun, project: models.Project):
        self.db, self.user, self.analysis, self.run, self.project = db, user, analysis, run, project
        self.counts: Dict[str, int] = {k: 0 for k in (
            "categories_created", "categories_reused", "values_created", "values_reused",
            "constraints_created", "constraints_skipped", "roles_set", "dt_rows_added", "dt_rows_skipped")}
        self.warnings: List[str] = []
        self.cats: Dict[str, models.Category] = {}            # Schluessel: Kategoriename (casefold)
        self.vals: Dict[Tuple[str, str], models.Value] = {}   # (Kategorie, Wert), auch Unterklassen
        for c in db.query(models.Category).filter(models.Category.project_id == project.id):
            self.cats.setdefault(_key(c.name), c)
            for v in c.values:
                self.vals.setdefault((_key(c.name), _key(v.value)), v)

    # -- Herkunft --------------------------------------------------------------------------
    def _trace(self, element_type: str, element_id: Optional[int], name: str, s: AiSuggestion,
               run: AiRun, note: Optional[str] = None) -> None:
        exists = self.db.query(AiTrace.id).filter(
            AiTrace.project_id == self.project.id, AiTrace.element_type == element_type,
            AiTrace.element_id == element_id, AiTrace.suggestion_id == s.id).first()
        if exists and element_id is not None:
            return
        self.db.add(AiTrace(
            project_id=self.project.id, element_type=element_type, element_id=element_id, element_name=name[:500],
            analysis_id=self.analysis.id, analysis_title=self.analysis.title, run_id=run.id,
            requirement_id=run.requirement_id, requirement_title=run.requirement_title, suggestion_id=s.id,
            source_quote=s.source_quote, note=note, created_by=self.user.id, created_by_name=self.user.username))

    def _stamp(self, obj) -> None:
        obj.last_modified_by = self.user.id
        obj.last_modified_at = _now()

    # -- Kategorien und Werte -----------------------------------------------------------------
    def _accepted(self, run: AiRun, kind: str) -> List[AiSuggestion]:
        return (self.db.query(AiSuggestion)
                .filter(AiSuggestion.run_id == run.id, AiSuggestion.kind == kind, AiSuggestion.status == "accepted")
                .order_by(AiSuggestion.position, AiSuggestion.id).all())

    def _category(self, s: AiSuggestion) -> models.Category:
        c = self.cats.get(_key(s.name))
        if c is not None:
            self.counts["categories_reused"] += 1
        else:
            order = (self.db.query(func.max(models.Category.order_index))
                     .filter(models.Category.project_id == self.project.id).scalar())
            c = models.Category(project_id=self.project.id, name=s.name.strip()[:200],
                                order_index=(order if order is not None else -1) + 1)
            self._stamp(c)
            self.db.add(c)
            self.db.flush()
            self.cats[_key(c.name)] = c
            self.counts["categories_created"] += 1
        self._trace("category", c.id, c.name, s, self.run)
        return c

    def _value(self, s: AiSuggestion, cat: models.Category, parent: Optional[models.Value]) -> models.Value:
        k = (_key(cat.name), _key(s.name))
        v = self.vals.get(k)
        if v is not None:
            self.counts["values_reused"] += 1
        else:
            order = (self.db.query(func.max(models.Value.order_index))
                     .filter(models.Value.category_id == cat.id).scalar())
            v = models.Value(category_id=cat.id, value=s.name.strip()[:500], allowed=s.value_kind != "invalid",
                             order_index=(order if order is not None else -1) + 1,
                             parent_value_id=parent.id if parent is not None else None)
            self._stamp(v)
            self.db.add(v)
            self.db.flush()
            self.vals[k] = v
            self.counts["values_created"] += 1
        self._trace("value", v.id, f"{cat.name} = {v.value}", s, self.run,
                    note="boundary" if s.value_kind == "boundary" or self.group == "boundary" else None)
        return v

    group = "ec"

    def values(self, group: str = "ec", category_id: Optional[int] = None) -> None:
        """Kategorien mit Werten einer Gruppe; Grenzwerte immer nur einer Kategorie je Projekt (category_id)."""
        self.group = group
        accepted = {s.id: s for s in self.db.query(AiSuggestion).filter(
            AiSuggestion.run_id == self.run.id, AiSuggestion.status == "accepted")}
        kids: Dict[int, List[AiSuggestion]] = {}
        for s in sorted(accepted.values(), key=lambda x: (x.position, x.id)):
            if s.parent_id is not None:
                kids.setdefault(s.parent_id, []).append(s)

        def walk(s: AiSuggestion, cat: models.Category, parent: Optional[models.Value]) -> None:
            v = self._value(s, cat, parent)
            for k in kids.get(s.id, []):
                walk(k, cat, v)

        for c in self._accepted(self.run, "category"):
            if category_id is not None and c.id != category_id:
                continue
            top = [s for s in kids.get(c.id, []) if s.kind == "value" and group_of(s) == group]
            if not top:   # Kategorie ohne Werte dieser Gruppe gehoert nicht in dieses Projekt
                continue
            cat = self._category(c)
            for s in top:
                walk(s, cat, None)

    # -- Constraints ----------------------------------------------------------------------------
    def _ast_atom(self, a: dict) -> Optional[dict]:
        cat = self.cats.get(_key(a.get("category", "")))
        if cat is None:
            return None
        ids = []
        for name in a.get("values") or []:
            v = self.vals.get((_key(cat.name), _key(name)))
            if v is None:
                return None
            ids.append(v.id)
        if not ids:
            return None
        op = a.get("op", "eq")
        if op in ("eq", "ne"):
            if len(ids) == 1:
                return {"op": op, "category_id": cat.id, "value_id": ids[0]}
            op = "in" if op == "eq" else "not_in"
        return {"op": op, "category_id": cat.id, "value_ids": ids}

    def _ast_all(self, atoms: List[dict]) -> Optional[dict]:
        out = [self._ast_atom(a) for a in atoms]
        if not out or any(x is None for x in out):
            return None
        return out[0] if len(out) == 1 else {"op": "and", "args": out}

    def constraints(self, rules_run: AiRun) -> None:
        names = {_key(n) for (n,) in self.db.query(models.Constraint.name)
                 .filter(models.Constraint.project_id == self.project.id)}
        for s in self._accepted(rules_run, "constraint"):
            data = json.loads(s.data_json or "{}")
            kind = data.get("kind")
            if _key(s.name) in names:
                self.counts["constraints_skipped"] += 1
                self.warnings.append(f"constraint_exists:{s.name}")
                continue
            cond = self._ast_all(data.get("if") or [])
            ast = {"kind": kind, "condition": cond}
            if kind == "implies":
                ast["consequence"] = self._ast_all(data.get("then") or [])
            ok = cond is not None and (kind != "implies" or ast["consequence"] is not None)
            if not ok or not validate_ast(ast)[0]:
                self.counts["constraints_skipped"] += 1
                self.warnings.append(f"constraint_unresolved:{s.name}")
                continue
            c = models.Constraint(project_id=self.project.id, name=s.name.strip()[:300], kind=kind,
                                  expression_json=json.dumps(ast, ensure_ascii=False), is_valid=True)
            self._stamp(c)
            self.db.add(c)
            self.db.flush()
            names.add(_key(c.name))
            self.counts["constraints_created"] += 1
            self._trace("constraint", c.id, c.name, s, rules_run)

    # -- Entscheidungstabelle -------------------------------------------------------------------
    def decision_table(self, rules_run: AiRun) -> None:
        from ..services_decision_table_state import save_state

        for s in self._accepted(rules_run, "dt_role"):
            role = json.loads(s.data_json or "{}").get("role")
            cat = self.cats.get(_key(s.name))
            if cat is None or role not in ("cause", "effect"):
                self.warnings.append(f"role_unresolved:{s.name}")
                continue
            if cat.category_type == role:
                continue
            if cat.category_type != "standard":
                self.warnings.append(f"role_conflict:{cat.name}")
                continue
            cat.category_type = role
            self._stamp(cat)
            self.counts["roles_set"] += 1
        self.db.flush()

        rows = self._accepted(rules_run, "dt_rule")
        if not rows:
            return
        causes = [c for c in self.cats.values() if c.category_type == "cause"]
        effects = [c for c in self.cats.values() if c.category_type == "effect"]
        cause_ids = {str(c.id) for c in causes}
        effect_ids = {str(c.id) for c in effects}
        state = self.db.get(models.DecisionTableState, self.project.id)
        existing = json.loads(state.data).get("rules", []) if state else []
        mode = state.effect_mode if state and existing else "text"
        if mode == "binary":
            self.warnings.append("effects_binary")

        def full(rule: dict) -> dict:
            c = {k: rule.get("causes", {}).get(k, DONT_CARE) for k in sorted(cause_ids)}
            e = {k: rule.get("effects", {}).get(k) for k in sorted(effect_ids)}
            return {"causes": c, "effects": e}

        merged = [full(r) for r in existing]
        seen = {json.dumps(r, sort_keys=True) for r in merged}
        added: List[Tuple[AiSuggestion, str]] = []
        for s in rows:
            data = json.loads(s.data_json or "{}")
            rule: dict = {"causes": {}, "effects": {}}
            ok = True
            for part, ids in (("causes", cause_ids), ("effects", effect_ids)):
                for name, value in (data.get(part) or {}).items():
                    cat = self.cats.get(_key(name))
                    if cat is None or str(cat.id) not in ids:
                        ok = False
                        break
                    if value == DONT_CARE:
                        rule[part][str(cat.id)] = DONT_CARE if part == "causes" else None
                        continue
                    v = self.vals.get((_key(cat.name), _key(value)))
                    if v is None:
                        ok = False
                        break
                    rule[part][str(cat.id)] = ("X" if mode == "binary" else v.value) if part == "effects" else v.value
            if not ok:
                self.counts["dt_rows_skipped"] += 1
                self.warnings.append(f"dt_row_unresolved:{s.name}")
                continue
            r = full(rule)
            sig = json.dumps(r, sort_keys=True)
            if sig in seen:
                self.counts["dt_rows_skipped"] += 1
                continue
            seen.add(sig)
            merged.append(r)
            text = " ".join(f"{n}={v}" for n, v in list((data.get("causes") or {}).items())
                            + list((data.get("effects") or {}).items()))
            added.append((s, f"{s.name}: {text}"))
        if not added:
            return
        save_state(self.db, self.project.id, merged, mode, commit=False)
        self.counts["dt_rows_added"] += len(added)
        for s, text in added:
            self._trace("dt_rule", None, text, s, rules_run)


def transfer(db: Session, user: User, analysis: AiAnalysis, run: AiRun, project: models.Project,
             rules_run: Optional[AiRun], include_constraints: bool, include_decision_table: bool,
             dry_run: bool, group: str = "ec", category_id: Optional[int] = None) -> dict:
    t = Transfer(db, user, analysis, run, project)
    t.values(group, category_id)
    if rules_run is not None and group == "ec":
        if include_constraints:
            t.constraints(rules_run)
        if include_decision_table:
            t.decision_table(rules_run)
    project.last_modified_by = user.id
    project.last_modified_at = _now()
    db.flush()
    out = {"project_id": project.id, "project_name": project.name, "dry_run": dry_run, "group": group,
           "project_group": project.group.name if project.group else None,
           **t.counts, "warnings": t.warnings}
    if dry_run:
        db.rollback()
    else:
        db.commit()
    return out
