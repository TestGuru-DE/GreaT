"""REQ-6013: Export eines Projekts als GreatModel.

Liest alle Daten aus der DB und erzeugt ein GreatModel-Objekt.
Nicht enthalten: Generierungen, Benutzer, IDs, Zeitstempel.
Referenzen ueber Namen (Kategoriename, Wertname), nicht IDs.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app import models
from app.logging_config import get_logger

from app.project_info import AttachmentRef, load_info

from .models import GreatModel, ModelCategory, ModelConstraint, ModelRule, ModelValue

log = get_logger(__name__)


def export_model(db: Session, project_id: int) -> GreatModel:
    """Exportiert ein Projekt als GreatModel.

    Args:
        db: Datenbank-Session
        project_id: ID des zu exportierenden Projekts

    Returns:
        GreatModel-Objekt mit allen Kategorien, Werten und Regeln.

    Raises:
        ValueError: Wenn Projekt nicht existiert.
    """
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise ValueError(f"Project {project_id} not found")

    # Kategorie-ID -> Name Mapping
    cat_id_to_name: dict[int, str] = {}

    # Kategorien exportieren
    categories = []
    for cat in sorted(project.categories, key=lambda c: c.order_index):
        cat_id_to_name[cat.id] = cat.name

        cat_values = []
        for val in sorted(cat.values, key=lambda v: v.order_index):
            cat_values.append(ModelValue(
                value=val.value,
                risk_weight=val.risk_weight,
                vtype=val.vtype,
                allowed=val.allowed,
                order_index=val.order_index,
                is_default=val.is_default,
            ))

        categories.append(ModelCategory(
            name=cat.name,
            order_index=cat.order_index,
            is_result=cat.is_result,
            category_type=cat.category_type,
            risk_weight=cat.risk_weight or 1,
            values=cat_values,
        ))

    # Regeln exportieren (Referenzen ueber Namen)
    rules = []
    for rule in project.rules:
        if_cat_name = cat_id_to_name.get(rule.if_category_id, "")
        then_cat_name = cat_id_to_name.get(rule.then_category_id, "")

        if not if_cat_name or not then_cat_name:
            log.warning(
                "Rule %d references missing category, skipping",
                rule.id,
            )
            continue

        rules.append(ModelRule(
            type=rule.type,
            name=rule.name or None,
            if_category_name=if_cat_name,
            if_value=rule.if_value,
            then_category_name=then_cat_name,
            then_value=rule.then_value or "",
            then_values_json=rule.then_values_json,
        ))

    # Decision Constraints (optional)
    from app.models.decision_table_constraint import DecisionTableConstraint
    from .models import ModelDecisionConstraint

    decision_constraints = []
    constraints_dt = db.query(DecisionTableConstraint).filter(
        DecisionTableConstraint.project_id == project_id
    ).all()
    from app.dt_constraint_targets import targets_to_names
    dt_id_to_name = {c.id: c.name for c in project.categories}
    for dc in constraints_dt:
        named = targets_to_names(dc.targets, dt_id_to_name)
        if named is None:
            continue  # verweist auf geloeschte Kategorie
        decision_constraints.append(ModelDecisionConstraint(
            constraint_type=dc.constraint_type,
            targets=named,
            description=dc.description,
        ))

    # REQ-6001 AK-10: Constraints export (IDs -> Namen)
    import json as json_mod
    # Wert-ID -> Name Mapping
    val_id_to_name: dict[int, str] = {}
    for cat in project.categories:
        for val in cat.values:
            val_id_to_name[val.id] = val.value

    def _resolve_expression(expr: dict) -> dict:
        """Konvertiert category_id/value_id in category_name/value_name."""
        if not isinstance(expr, dict):
            return expr
        resolved = {}
        for k, v in expr.items():
            if k == "category_id" and isinstance(v, int):
                resolved[k] = cat_id_to_name.get(v, f"unknown_{v}")
            elif k == "value_id" and isinstance(v, int):
                resolved[k] = val_id_to_name.get(v, f"unknown_{v}")
            elif k == "value_ids" and isinstance(v, list):
                resolved[k] = [val_id_to_name.get(vid, f"unknown_{vid}") for vid in v]
            elif isinstance(v, dict):
                resolved[k] = _resolve_expression(v)
            elif isinstance(v, list):
                resolved[k] = [_resolve_expression(item) if isinstance(item, dict) else item for item in v]
            else:
                resolved[k] = v
        return resolved

    constraint_models = []
    for c in db.query(models.Constraint).filter(
        models.Constraint.project_id == project_id
    ).all():
        # expression_json is stored as JSON string
        expr_raw = json_mod.loads(c.expression_json) if c.expression_json else {}
        expr_resolved = _resolve_expression(expr_raw)
        constraint_models.append(ModelConstraint(
            name=c.name,
            kind=c.kind,
            expression=expr_resolved,
            is_valid=c.is_valid,
        ))

    # Orakel-Regeln in Prioritaetsreihenfolge (IDs -> Namen)
    from .models import ModelOracleRule
    oracle_rule_models = []
    for r in (db.query(models.OracleRule).filter(models.OracleRule.project_id == project_id)
              .order_by(models.OracleRule.order_index, models.OracleRule.id)):
        cond = json_mod.loads(r.condition_json) if r.condition_json else None
        oracle_rule_models.append(ModelOracleRule(
            name=r.name,
            condition=_resolve_expression(cond) if cond else None,
            result_category=cat_id_to_name.get(r.result_category_id, f"unknown_{r.result_category_id}"),
            result_value=r.result_value,
            is_valid=r.is_valid,
        ))

    # BUG A-13 / REQ-6009: Seed-Saetze (Belegung ueber Kategorienamen)
    import json as _json
    from .models import ModelSeedSet
    seed_sets = []
    for seed_set in sorted(project.seed_sets, key=lambda s: (s.name, s.id)):
        cases = [_json.loads(sc.assignment_json or "{}")
                 for sc in sorted(seed_set.seed_cases, key=lambda c: (c.order_index, c.id))]
        seed_sets.append(ModelSeedSet(name=seed_set.name, cases=cases))

    result = GreatModel(
        schema_version=1,
        seed_sets=seed_sets,
        decision_table=_decision_table(db, project_id),
        project_name=project.name,
        categories=categories,
        rules=rules,
        decision_constraints=decision_constraints,
        constraints=constraint_models,
        oracle_rules=oracle_rule_models,
        project_info=_project_info(project),
        attachments=[AttachmentRef(filename=a.filename, content_type=a.content_type, size=a.size)
                     for a in project.attachments],
    )

    log.info("model_exported", project_id=project_id, project_name=project.name)
    return result


def _decision_table(db: Session, project_id: int):
    """Gespeicherte Entscheidungstabelle als ModelDecisionTable (oder None)."""
    from app.services_decision_table_state import state_to_named
    from .models import ModelDecisionTable

    named = state_to_named(db, project_id)
    return ModelDecisionTable(**named) if named else None


def _project_info(project):
    """Projektinformationen oder None, wenn keine erfasst sind (Dateien bleiben dann unveraendert)."""
    info = load_info(project.info_json)
    return None if info.is_empty() else info
