"""Uebernahme gepruefter KI-Vorschlaege in ein Projekt, mit Rueckverfolgbarkeit.

Uebernommen werden nur angenommene Vorschlaege:
- aus dem Werte-Lauf Kategorien, Werte und Unterklassen einer Gruppe: Aequivalenzklassen (fachliche
  Kombinationen, wahlweise mit Regeln) oder Grenzwerte (Wertebereiche, eigenes Projekt). Gleichnamige
  Kategorien und Werte des Zielprojekts (ohne Gross/Klein) werden weiterverwendet, nicht doppelt angelegt.
  Ungueltige Werte (bei Grenzwerten: ausserhalb des Bereichs) werden nicht erlaubte Werte; die Herkunft
  von Grenzwerten vermerkt "boundary".
- wahlweise aus einem Regel-Lauf dieses Werte-Laufs die Constraints (gleichnamige werden uebersprungen).
- die Entscheidungstabelle eines Regel-Laufs in ein eigenes Projekt (Gruppe "dt"): Ursachen und Wirkungen
  werden Kategorien vom Typ Ursache/Wirkung mit den Werten ja/nein, dazu die Constraints E/O/I/R/M und die
  Regelzeilen (binaer: Y/N/-, Wirkung X). Regelzeilen werden an eine bestehende Tabelle angehaengt,
  doppelte Zeilen und Constraints uebersprungen.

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
from ..models.decision_table_constraint import DecisionTableConstraint
from .analysis_run import group_of, strip_kind_suffix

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
            "constraints_created", "constraints_skipped", "roles_set", "dt_rows_added", "dt_rows_skipped",
            "dt_constraints_created", "dt_constraints_skipped")}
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
            # Aeltere Laeufe: die KI hat die Art an den Namen gehaengt ("bis 2 kg (gültig)")
            v = (self.vals.get((_key(cat.name), _key(name)))
                 or self.vals.get((_key(cat.name), _key(strip_kind_suffix(name)))))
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

    @staticmethod
    def _sig(expression_json: Optional[str]) -> str:
        """Inhalt eines Constraints, unabhaengig von Formatierung und Reihenfolge (UND/ODER, Wertlisten)."""
        def norm(x):
            if isinstance(x, dict):
                out = {k: norm(v) for k, v in x.items()}
                if out.get("op") in ("and", "or") and isinstance(out.get("args"), list):
                    out["args"] = sorted(out["args"], key=lambda a: json.dumps(a, sort_keys=True))
                if isinstance(out.get("value_ids"), list):
                    out["value_ids"] = sorted(out["value_ids"])
                return out
            if isinstance(x, list):
                return [norm(v) for v in x]
            return x
        try:
            return json.dumps(norm(json.loads(expression_json or "{}")), sort_keys=True)
        except ValueError:
            return expression_json or ""

    def constraints(self, rules_run: AiRun) -> None:
        """Constraints anlegen. Doppelt ist ein Constraint mit gleichem Inhalt, nicht mit gleichem Namen: die KI
        benennt verschiedene Regeln oft gleich (z. B. je Mass "Kein Tarif Masse ueberschritten")."""
        existing = self.db.query(models.Constraint).filter(models.Constraint.project_id == self.project.id).all()
        names = {_key(c.name) for c in existing}
        sigs = {self._sig(c.expression_json) for c in existing}
        for s in self._accepted(rules_run, "constraint"):
            data = json.loads(s.data_json or "{}")
            kind = data.get("kind")
            cond = self._ast_all(data.get("if") or [])
            ast = {"kind": kind, "condition": cond}
            if kind == "implies":
                ast["consequence"] = self._ast_all(data.get("then") or [])
            ok = cond is not None and (kind != "implies" or ast["consequence"] is not None)
            if not ok or not validate_ast(ast)[0]:
                self.counts["constraints_skipped"] += 1
                self.warnings.append(f"constraint_unresolved:{s.name}")
                continue
            expr = json.dumps(ast, ensure_ascii=False)
            if self._sig(expr) in sigs:
                self.counts["constraints_skipped"] += 1
                self.warnings.append(f"constraint_exists:{s.name}")
                continue
            name = s.name.strip()[:290]
            if _key(name) in names:              # gleicher Name, anderer Inhalt: Namen eindeutig machen
                n = 2
                while _key(f"{name} ({n})") in names:
                    n += 1
                name = f"{name} ({n})"
            c = models.Constraint(project_id=self.project.id, name=name, kind=kind,
                                  expression_json=expr, is_valid=True)
            self._stamp(c)
            self.db.add(c)
            self.db.flush()
            names.add(_key(c.name))
            sigs.add(self._sig(expr))
            self.counts["constraints_created"] += 1
            self._trace("constraint", c.id, c.name, s, rules_run)

    # -- Entscheidungstabelle als eigenes Projekt ------------------------------------------------
    def decision_table_project(self, rules_run: AiRun) -> None:
        from ..services_decision_table_state import save_state

        roles = self._accepted(rules_run, "dt_role")
        ids: Dict[str, Tuple[models.Category, str]] = {}      # Name der Bedingung -> (Kategorie, Rolle)
        order = (self.db.query(func.max(models.Category.order_index))
                 .filter(models.Category.project_id == self.project.id).scalar())
        order = order if order is not None else -1
        for s in roles:
            role = json.loads(s.data_json or "{}").get("role")
            if role not in ("cause", "effect"):
                continue
            cat = self.cats.get(_key(s.name))
            if cat is None:
                order += 1
                cat = models.Category(project_id=self.project.id, name=s.name.strip()[:200], order_index=order,
                                      category_type=role)
                self._stamp(cat)
                self.db.add(cat)
                self.db.flush()
                self.cats[_key(cat.name)] = cat
                self.counts["categories_created"] += 1
            else:
                self.counts["categories_reused"] += 1
                if cat.category_type != role:
                    if cat.category_type != "standard":
                        self.warnings.append(f"role_conflict:{cat.name}")
                        continue
                    cat.category_type = role
                    self._stamp(cat)
                    self.counts["roles_set"] += 1
            for i, word in enumerate(("ja", "nein")):
                if (_key(cat.name), word) not in self.vals:
                    v = models.Value(category_id=cat.id, value=word, order_index=i)
                    self._stamp(v)
                    self.db.add(v)
                    self.db.flush()
                    self.vals[(_key(cat.name), word)] = v
                    self.counts["values_created"] += 1
            ids[s.name] = (cat, role)
            self._trace("category", cat.id, cat.name, s, rules_run)
        self.db.flush()

        # Constraints E/O/I/R/M (Ziele als Kategorie-IDs, wie im Constraint-Dialog)
        existing = {(c.constraint_type, json.dumps(c.targets, sort_keys=True)) for c in self.db.query(
            DecisionTableConstraint).filter(DecisionTableConstraint.project_id == self.project.id)}
        for s in self._accepted(rules_run, "dt_constraint"):
            data = json.loads(s.data_json or "{}")
            ctype = data.get("type")
            want = "effect" if ctype == "M" else "cause"
            names = data.get("targets") or [data.get("from"), data.get("to")]
            found = [ids.get(n) for n in names]
            if not names or any(f is None or f[1] != want for f in found):
                self.counts["dt_constraints_skipped"] += 1
                self.warnings.append(f"dt_constraint_unresolved:{s.name}")
                continue
            cat_ids = [f[0].id for f in found]
            targets = cat_ids if ctype in ("E", "O", "I") else {"from": cat_ids[0], "to": cat_ids[1]}
            sig = (ctype, json.dumps(targets, sort_keys=True))
            if sig in existing:
                self.counts["dt_constraints_skipped"] += 1
                continue
            existing.add(sig)
            dc = DecisionTableConstraint(project_id=self.project.id, constraint_type=ctype, targets=targets,
                                                description=s.name[:255])
            self.db.add(dc)
            self.db.flush()
            self.counts["dt_constraints_created"] += 1
            self._trace("dt_constraint", dc.id, s.name, s, rules_run)

        rows = self._accepted(rules_run, "dt_rule")
        if not rows:
            return
        cause_ids = sorted(str(c.id) for c, r in ids.values() if r == "cause")
        effect_ids = sorted(str(c.id) for c, r in ids.values() if r == "effect")
        state = self.db.get(models.DecisionTableState, self.project.id)
        old = json.loads(state.data).get("rules", []) if state else []
        if state and old and state.effect_mode != "binary":
            self.warnings.append("effects_text")
        all_causes = sorted({k for r in old for k in (r.get("causes") or {})} | set(cause_ids))
        all_effects = sorted({k for r in old for k in (r.get("effects") or {})} | set(effect_ids))

        def full(rule: dict) -> dict:
            return {"causes": {k: rule.get("causes", {}).get(k, DONT_CARE) for k in all_causes},
                    "effects": {k: rule.get("effects", {}).get(k) for k in all_effects}}

        merged = [full(r) for r in old]
        seen = {json.dumps(r, sort_keys=True) for r in merged}
        added: List[Tuple[AiSuggestion, str]] = []
        for s in rows:
            data = json.loads(s.data_json or "{}")
            rule: dict = {"causes": {}, "effects": {}}
            ok = True
            for part, want in (("causes", "cause"), ("effects", "effect")):
                for name, value in (data.get(part) or {}).items():
                    if value == DONT_CARE:          # "egal" braucht keine angenommene Bedingung
                        continue
                    hit = ids.get(name)
                    if hit is None or hit[1] != want:
                        ok = False
                        break
                    if part == "causes":
                        rule[part][str(hit[0].id)] = {"ja": "Y", "nein": "N"}.get(value, DONT_CARE)
                    else:
                        rule[part][str(hit[0].id)] = "X" if value == "X" else None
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
                            + list((data.get("effects") or {}).items()) if v != DONT_CARE)
            added.append((s, f"{s.name}: {text}"))
        if not added:
            return
        save_state(self.db, self.project.id, merged, "binary", commit=False)
        self.counts["dt_rows_added"] += len(added)
        for s, text in added:
            self._trace("dt_rule", None, text, s, rules_run)

    # -- Entscheidungstabelle (alte Regel-Laeufe: Rollen auf Kategorien) -------------------------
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


def has_decision_table(db: Session, rules_run: Optional[AiRun]) -> bool:
    """Hat der Regel-Lauf angenommene Ursachen fuer eine Entscheidungstabelle?"""
    if rules_run is None:
        return False
    for s in db.query(AiSuggestion).filter(AiSuggestion.run_id == rules_run.id, AiSuggestion.kind == "dt_role",
                                           AiSuggestion.status == "accepted"):
        if json.loads(s.data_json or "{}").get("role") == "cause":
            return True
    return False


def is_legacy_decision_table(db: Session, rules_run: AiRun) -> bool:
    """Alte Regel-Laeufe: Ursachen/Wirkungen sind Kategorienamen, Zellen Werte (keine ja/nein-Bedingungen)."""
    for s in db.query(AiSuggestion).filter(AiSuggestion.run_id == rules_run.id, AiSuggestion.kind == "dt_rule"):
        cells = json.loads(s.data_json or "{}").get("causes") or {}
        if any(v not in ("ja", "nein", DONT_CARE) for v in cells.values()):
            return True
    return False


def transfer(db: Session, user: User, analysis: AiAnalysis, run: AiRun, project: models.Project,
             rules_run: Optional[AiRun], include_constraints: bool, include_decision_table: bool,
             dry_run: bool, group: str = "ec", category_id: Optional[int] = None) -> dict:
    t = Transfer(db, user, analysis, run, project)
    if group == "dt":
        t.decision_table_project(rules_run)
    else:
        t.values(group, category_id)
    if rules_run is not None and group == "ec":
        if include_constraints:
            t.constraints(rules_run)
        # Die Entscheidungstabelle ist ein eigenes Projekt (Gruppe "dt"); nur alte Regel-Laeufe,
        # deren Ursachen/Wirkungen Kategorien sind, haengen sie noch an dieses Projekt an.
        if include_decision_table and is_legacy_decision_table(db, rules_run):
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
