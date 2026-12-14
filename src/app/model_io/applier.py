"""REQ-6013: Import/Aktualisierung eines Projekts aus GreatModel.

- Als neues Projekt: Name aus Datei, bei Konflikt Suffix
- Als Aktualisierung: Transaktion, bestehende Generierungen bleiben
- Fehler -> Rollback, nichts wird geaendert
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app import models
from app.logging_config import get_logger

from .models import GreatModel, ModelConstraint
from .serializers import parse_input

log = get_logger(__name__)


def apply_model(
    db: Session,
    project_id: Optional[int],
    content: str | Dict[str, Any],
    format: str = "yaml",
) -> models.Project:
    """Importiert oder aktualisiert ein Projekt aus einem Modell.

    Args:
        db: Datenbank-Session
        project_id: None fuer neues Projekt, ID fuer Aktualisierung
        content: YAML/JSON-String oder Dict
        format: "yaml", "json" oder "dict"

    Returns:
        Das importierte/aktualisierte Projekt.

    Raises:
        ValueError: Bei Validierungsfehlern oder fehlendem Projekt.
    """
    # Modell parsen
    if isinstance(content, dict):
        model = GreatModel(**content)
    else:
        model = parse_input(content, format)

    # Validieren
    from .validator import validate_model
    errors = validate_model(model.model_dump(mode="json"))
    if errors:
        error_msgs = [f"{e.path}: {e.message}" for e in errors]
        raise ValueError(f"Modell-Validierung fehlgeschlagen: {'; '.join(error_msgs)}")

    if project_id is None:
        return _create_new_project(db, model)
    else:
        return _update_existing_project(db, project_id, model)


class ProjectNameConflict(ValueError):
    """BUG A-13: Zielname gehoert bereits einem anderen Projekt."""


def _project_by_name(db: Session, name: str) -> Optional[models.Project]:
    """Projekt mit diesem Namen, ohne Gross-/Kleinschreibung (wie beim Anlegen)."""
    from app.name_validation import find_project_by_name
    return find_project_by_name(db, name)


def _apply_decision_table(db: Session, project: models.Project, decision_table) -> None:
    """Gespeicherte Entscheidungstabelle aus dem Modell uebernehmen (oder entfernen, wenn leer)."""
    from app.services_decision_table_state import state_from_named

    existing = db.get(models.DecisionTableState, project.id)
    if existing is not None:
        db.delete(existing)
        db.flush()
    if decision_table is not None:
        state_from_named(db, project.id, decision_table.model_dump(by_alias=True), commit=False)


def _apply_project_info(project: models.Project, model: GreatModel) -> None:
    """Projektinformationen uebernehmen; die Anhangliste ist nur informativ (Inhalte nur in der Sicherung)."""
    from app.project_info import dump_info
    project.info_json = dump_info(model.project_info) if model.project_info is not None else None


def _apply_seed_sets(db: Session, project: models.Project, model: GreatModel) -> None:
    """BUG A-13 / REQ-6009: Seed-Saetze aus dem Modell anlegen."""
    import json as json_mod

    for seed_set_data in model.seed_sets:
        seed_set = models.SeedSet(project_id=project.id, name=seed_set_data.name)
        db.add(seed_set)
        db.flush()
        for index, case in enumerate(seed_set_data.cases):
            db.add(models.SeedCase(seed_set_id=seed_set.id, order_index=index,
                                   assignment_json=json_mod.dumps(case, ensure_ascii=False)))


def _create_new_project(db: Session, model: GreatModel) -> models.Project:
    """Erstellt ein neues Projekt aus dem Modell.

    Bei Namenskonflikt: Suffix _imported_{n}.
    """
    name = model.project_name

    # Namenskonflikt-Handling
    existing = _project_by_name(db, name)
    if existing:
        counter = 1
        while True:
            candidate = f"{name}_imported_{counter}"
            if not _project_by_name(db, candidate):
                name = candidate
                break
            counter += 1
            if counter > 100:
                raise ValueError(f"Zu viele Konflikte fuer Projekt '{name}'")

    project = models.Project(name=name)
    db.add(project)
    db.flush()

    cat_name_to_id, catval_to_id = _apply_categories(db, project, model)
    _apply_rules(db, project, model, cat_name_to_id)
    _apply_decision_constraints(db, project, model, cat_name_to_id)
    _apply_constraints(db, project, model, cat_name_to_id, catval_to_id)
    _apply_seed_sets(db, project, model)
    _apply_decision_table(db, project, model.decision_table)
    _apply_project_info(project, model)

    db.commit()
    log.info("model_imported_new", project_id=project.id, project_name=project.name)
    return project


def _update_existing_project(
    db: Session,
    project_id: int,
    model: GreatModel,
) -> models.Project:
    """Aktualisiert ein bestehendes Projekt aus dem Modell.

    - Bestehende Generierungen bleiben unveraendert (Historie)
    - Kategorien/Werte/Regeln werden synchronisiert
    - Transaktion: bei Fehler -> Rollback
    """
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise ValueError(f"Project {project_id} not found")

    # BUG A-13: Umbenennen auf den Namen eines anderen Projekts ist ein Konflikt
    other = _project_by_name(db, model.project_name)
    if other is not None and other.id != project.id:
        raise ProjectNameConflict(model.project_name)

    # Projektname aktualisieren (falls geaendert)
    project.name = model.project_name

    # Entscheidungstabelle vor dem Neuanlegen der Kategorien sichern (sie verweist auf Kategorie-IDs)
    from app.services_decision_table_state import state_to_named
    previous_decision_table = state_to_named(db, project_id)

    # Bestehende Kategorien loeschen (wird durch neue ersetzt)
    for cat in project.categories:
        for val in cat.values:
            db.delete(val)
        db.delete(cat)

    # Bestehende Regeln loeschen
    for rule in project.rules:
        db.delete(rule)

    # Bestehende Decision Constraints loeschen
    from app.models.decision_table_constraint import DecisionTableConstraint
    db.query(DecisionTableConstraint).filter(
        DecisionTableConstraint.project_id == project_id
    ).delete(synchronize_session=False)

    # Orakel-Regeln werden aus dem Modell neu angelegt
    db.query(models.OracleRule).filter(models.OracleRule.project_id == project_id).delete(
        synchronize_session=False)

    # REQ-6001 AK-10: Bestehende Constraints loeschen
    db.query(models.Constraint).filter(
        models.Constraint.project_id == project_id
    ).delete(synchronize_session=False)

    db.flush()

    # Neue Kategorien/Werte/Regeln anlegen
    cat_name_to_id, catval_to_id = _apply_categories(db, project, model)
    _apply_rules(db, project, model, cat_name_to_id)
    _apply_decision_constraints(db, project, model, cat_name_to_id)
    _apply_constraints(db, project, model, cat_name_to_id, catval_to_id)
    if "seed_sets" in model.model_fields_set:
        # Aeltere Dateien ohne seedSets lassen vorhandene Seed-Saetze unberuehrt
        for seed_set in list(project.seed_sets):
            db.delete(seed_set)
        db.flush()
        _apply_seed_sets(db, project, model)
    if "decision_table" in model.model_fields_set:
        _apply_decision_table(db, project, model.decision_table)
    elif previous_decision_table:
        from app.services_decision_table_state import state_from_named
        state_from_named(db, project.id, previous_decision_table, commit=False)
    if "project_info" in model.model_fields_set:
        # Aeltere Dateien ohne projectInfo lassen vorhandene Informationen unberuehrt
        _apply_project_info(project, model)

    db.commit()
    log.info("model_updated", project_id=project.id, project_name=project.name)
    return project


def _apply_categories(
    db: Session,
    project: models.Project,
    model: GreatModel,
) -> tuple[dict[str, int], dict[tuple[str, str], int]]:
    """Tragt Kategorien und Werte in die DB ein.
    
    Returns:
        (cat_name_to_id, catval_to_id) Mappings fuer nachfolgende Funktionen.
    """
    cat_name_to_id: dict[str, int] = {}
    catval_to_id: dict[tuple[str, str], int] = {}

    for cat_data in model.categories:
        cat = models.Category(
            name=cat_data.name,
            project_id=project.id,
            order_index=cat_data.order_index,
            is_result=cat_data.is_result,
            category_type=cat_data.category_type,
            risk_weight=cat_data.risk_weight,
        )
        db.add(cat)
        db.flush()
        cat_name_to_id[cat_data.name] = cat.id

        for val_data in cat_data.values:
            val = models.Value(
                value=val_data.value,
                category_id=cat.id,
                risk_weight=val_data.risk_weight,
                vtype=val_data.vtype,
                allowed=val_data.allowed,
                order_index=val_data.order_index,
                is_default=val_data.is_default,
            )
            db.add(val)
            db.flush()
            catval_to_id[(cat_data.name, val_data.value)] = val.id

    return cat_name_to_id, catval_to_id


def _apply_rules(
    db: Session,
    project: models.Project,
    model: GreatModel,
    cat_name_to_id: dict[str, int],
) -> None:
    """Tragt Regeln in die DB ein (Referenzen ueber Namen -> IDs)."""
    for rule_data in model.rules:
        if_cat_id = cat_name_to_id.get(rule_data.if_category_name)
        then_cat_id = cat_name_to_id.get(rule_data.then_category_name)

        if not if_cat_id or not then_cat_id:
            log.warning(
                "Rule references missing category, skipping: %s",
                rule_data.if_category_name,
            )
            continue

        rule = models.Rule(
            project_id=project.id,
            type=rule_data.type,
            name=rule_data.name or None,
            if_category_id=if_cat_id,
            if_value=rule_data.if_value,
            then_category_id=then_cat_id,
            then_value=rule_data.then_value or "",
            then_values_json=rule_data.then_values_json,
        )
        db.add(rule)


def _apply_decision_constraints(
    db: Session,
    project: models.Project,
    model: GreatModel,
    cat_name_to_id: Dict[str, int],
) -> None:
    """Tragt Decision Constraints in die DB ein (optional, EPIC-20).

    Ziele stehen in der Datei als Kategorienamen und werden auf die neuen IDs abgebildet;
    nicht aufloesbare Constraints werden uebersprungen (statt ins Leere zu zeigen).
    """
    from app.dt_constraint_targets import targets_from_names
    from app.models.decision_table_constraint import DecisionTableConstraint

    for dc_data in model.decision_constraints:
        targets = targets_from_names(dc_data.targets, cat_name_to_id, cat_name_to_id.values())
        if targets is None:
            log.warning("decision_constraint_skipped", constraint_type=dc_data.constraint_type)
            continue
        dc = DecisionTableConstraint(
            project_id=project.id,
            constraint_type=dc_data.constraint_type,
            targets=targets,
            description=dc_data.description,
        )
        db.add(dc)


# ---------------------------------------------------------------------------
# REQ-6001 AK-10: Constraints import (Namen -> IDs)
# ---------------------------------------------------------------------------

def _apply_constraints(
    db: Session,
    project: models.Project,
    model: GreatModel,
    cat_name_to_id: dict[str, int],
    catval_to_id: dict[tuple[str, str], int],
) -> None:
    """Tragt Constraints in die DB ein (Referenzen ueber Namen -> IDs)."""

    def _resolve_expression(expr: dict) -> dict:
        """Konvertiert category_name/value_name zurueck zu category_id/value_id."""
        if not isinstance(expr, dict):
            return expr
        resolved = {}
        for k, v in expr.items():
            if k == "category_name" and isinstance(v, str):
                cat_id = cat_name_to_id.get(v)
                if cat_id is None:
                    log.warning("Constraint references unknown category '%s', skipping", v)
                    resolved[k] = None
                else:
                    resolved["category_id"] = cat_id
                continue
            if k == "value_name" and isinstance(v, str):
                # value_name allein ist nicht eindeutig; brauche category_name aus Parent
                # -> wird im aufrufenden Kontext geloescht
                resolved[k] = v
                continue
            if k == "value_names" and isinstance(v, list):
                resolved[k] = v
                continue
            if isinstance(v, dict):
                resolved[k] = _resolve_expression(v)
            elif isinstance(v, list):
                resolved[k] = [_resolve_expression(item) if isinstance(item, dict) else item for item in v]
            else:
                resolved[k] = v
        return resolved

    def _resolve_value_ids(expr: dict, parent_cat_name: str | None = None) -> dict:
        """Nachbearbeitung: value_name/value_names -> value_id/value_ids mit Kategorie-Kontext."""
        if not isinstance(expr, dict):
            return expr
        resolved = {}
        current_cat = parent_cat_name
        for k, v in expr.items():
            if k == "category_id" and isinstance(v, str):
                # Im Export ist category_id als Name gespeichert -> zurueck zu ID
                cat_id = cat_name_to_id.get(v)
                if cat_id is not None:
                    resolved["category_id"] = cat_id
                    current_cat = v
                else:
                    resolved["category_id"] = None
                continue
            if k == "category_id" and isinstance(v, int):
                # Bereits eine ID -> direkt uebernehmen und Kategoriename ermitteln
                resolved["category_id"] = v
                for cn, cid in cat_name_to_id.items():
                    if cid == v:
                        current_cat = cn
                        break
                continue
            if k == "category_name" and isinstance(v, str):
                current_cat = v
                if "category_id" not in resolved:
                    cat_id = cat_name_to_id.get(v)
                    if cat_id is not None:
                        resolved["category_id"] = cat_id
                continue
            if k == "value_id" and isinstance(v, str) and current_cat:
                val_id = catval_to_id.get((current_cat, v))
                if val_id is not None:
                    resolved["value_id"] = val_id
                else:
                    log.warning("Constraint references unknown value '%s' in category '%s'", v, current_cat)
                    resolved["value_id"] = None
                continue
            if k == "value_ids" and isinstance(v, list) and current_cat:
                val_ids = []
                for vn in v:
                    vid = catval_to_id.get((current_cat, vn))
                    if vid is not None:
                        val_ids.append(vid)
                    else:
                        log.warning("Constraint references unknown value '%s' in category '%s'", vn, current_cat)
                        val_ids.append(None)
                resolved["value_ids"] = val_ids
                continue
            # Uebrige Felder (op, kind, condition, consequence, args, arg)
            if isinstance(v, dict):
                child = _resolve_value_ids(v, current_cat)
                resolved[k] = child
                # Wenn das Kind eine category_id hat, aktualisiere current_cat fuer Geschwister
                if isinstance(child, dict) and "category_id" in child and isinstance(child["category_id"], int):
                    for cn, cid in cat_name_to_id.items():
                        if cid == child["category_id"]:
                            current_cat = cn
                            break
            elif isinstance(v, list):
                resolved[k] = [_resolve_value_ids(item, current_cat) if isinstance(item, dict) else item for item in v]
            else:
                resolved[k] = v
        return resolved

    from .validator import constraint_reference_errors
    values_by_cat = {c.name: {v.value for v in c.values} for c in model.categories}
    warnings: list[str] = getattr(project, "import_warnings", None) or []
    project.import_warnings = warnings

    for c_data in model.constraints:
        expr_raw = c_data.expression
        if not isinstance(expr_raw, dict):
            log.warning("Constraint '%s' has non-dict expression, skipping", c_data.name)
            continue

        # Schritt 1: category_name -> category_id + value_name -> value_id
        expr_resolved = _resolve_value_ids(expr_raw)

        # Pruefen ob alle category_id gueltig sind (None = nicht gefunden)
        def _has_none_ids(e: Any) -> bool:
            if not isinstance(e, dict):
                return False
            # Direkte ID-Felder pruefen
            if "category_id" in e and e["category_id"] is None:
                return True
            if "value_id" in e and e["value_id"] is None:
                return True
            if "value_ids" in e and isinstance(e["value_ids"], list) and None in e["value_ids"]:
                return True
            # Rekursiv in alle Werte
            for v in e.values():
                if _has_none_ids(v):
                    return True
            return False

        # BUG A-13: Jede Referenz muss im Modell existieren (Namen, keine IDs);
        # sonst wird das Constraint ungueltig importiert und gemeldet.
        reference_errors = constraint_reference_errors(expr_raw, values_by_cat, "expression")
        if reference_errors and c_data.is_valid:
            warnings.append(f"Constraint '{c_data.name}' wurde als ungueltig importiert: "
                            + "; ".join(e.message for e in reference_errors))

        if reference_errors or _has_none_ids(expr_resolved):
            log.warning("Constraint '%s' has unresolved references, marking invalid", c_data.name)
            import json as json_mod
            c = models.Constraint(
                project_id=project.id,
                name=c_data.name,
                kind=c_data.kind,
                expression_json=json_mod.dumps(expr_resolved, ensure_ascii=False),
                is_valid=False,
            )
        else:
            import json as json_mod2
            c = models.Constraint(
                project_id=project.id,
                name=c_data.name,
                kind=c_data.kind,
                expression_json=json_mod2.dumps(expr_resolved, ensure_ascii=False),
                is_valid=c_data.is_valid,
            )
        db.add(c)

    # Orakel-Regeln (gleiche Namensaufloesung wie bei den Constraints)
    import json as json_oracle

    def _unresolved(e: Any) -> bool:
        if not isinstance(e, dict):
            return False
        if e.get("category_id", 0) is None or e.get("value_id", 0) is None:
            return True
        if isinstance(e.get("value_ids"), list) and None in e["value_ids"]:
            return True
        return any(_unresolved(v) for v in e.values() if isinstance(v, dict)) or any(
            _unresolved(item) for v in e.values() if isinstance(v, list) for item in v)

    result_names = {c.name for c in model.categories if c.is_result}
    for index, r_data in enumerate(model.oracle_rules):
        result_cat_id = cat_name_to_id.get(r_data.result_category)
        if result_cat_id is None or r_data.result_category not in result_names:
            warnings.append(f"Orakel-Regel '{r_data.name}' wurde nicht importiert: "
                            f"'{r_data.result_category}' ist keine Ergebniskategorie des Modells.")
            continue
        cond = None
        valid = r_data.is_valid
        if isinstance(r_data.condition, dict):
            cond = _resolve_value_ids(r_data.condition)
            errors = constraint_reference_errors(r_data.condition, values_by_cat, "condition")
            if errors or _unresolved(cond):
                if valid:
                    detail = "; ".join(e.message for e in errors) or "Verweis nicht gefunden"
                    warnings.append(f"Orakel-Regel '{r_data.name}' wurde als ungueltig importiert: {detail}")
                valid = False
        db.add(models.OracleRule(
            project_id=project.id,
            name=r_data.name,
            order_index=index,
            condition_json=json_oracle.dumps(cond, ensure_ascii=False) if cond is not None else None,
            result_category_id=result_cat_id,
            result_value=r_data.result_value,
            is_valid=valid,
        ))
