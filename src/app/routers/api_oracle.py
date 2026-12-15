"""Orakel-Regeln: WENN Bedingung ueber Eingaben DANN Ergebniskategorie = Wert.

Endpunkte unter /api/v1/projects/{project_id}/:
- GET    oracle-rules                     – Regeln in Reihenfolge listen
- POST   oracle-rules                     – Regel anlegen (am Ende der Liste)
- PUT    oracle-rules/order               – Reihenfolge setzen
- PUT    oracle-rules/{oracle_rule_id}    – Regel aendern
- DELETE oracle-rules/{oracle_rule_id}   – Regel loeschen
- POST   oracle-rules/from-rule/{rule_id} – Abhaengigkeitsregel mit Ergebnis umwandeln
- POST   generations/{generation_id}/apply-oracle – Ergebnisse einer Generierung neu berechnen
- GET    generations/{generation_id}/oracle-check – Luecken und Widersprueche einer Generierung
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth_deps import require_api_capable, require_writer
from ..database import get_db
from ..oracle import apply_to_generation, check_generation, condition_errors, rule_condition
from ..project_access import project_access

router = APIRouter(tags=["Orakel-Regeln"], dependencies=[Depends(require_api_capable), Depends(project_access)])


def _project_or_404(db: Session, project_id: int) -> models.Project:
    project = db.get(models.Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    return project


def _rule_or_404(db: Session, project_id: int, rule_id: int) -> models.OracleRule:
    rule = db.get(models.OracleRule, rule_id)
    if rule is None or rule.project_id != project_id:
        raise HTTPException(status_code=404, detail="Orakel-Regel nicht gefunden")
    return rule


def _to_read(rule: models.OracleRule) -> schemas.OracleRuleRead:
    return schemas.OracleRuleRead(
        id=rule.id,
        project_id=rule.project_id,
        name=rule.name,
        order_index=rule.order_index,
        condition=rule_condition(rule),
        result_category_id=rule.result_category_id,
        result_category_name=rule.result_category.name if rule.result_category else None,
        result_value=rule.result_value,
        is_valid=rule.is_valid,
        last_modified_at=rule.last_modified_at,
        last_modified_by_name=rule.last_modified_by_name,
    )


def _check(db: Session, project_id: int, payload: schemas.OracleRuleWrite) -> None:
    cat = db.get(models.Category, payload.result_category_id)
    if cat is None or cat.project_id != project_id:
        raise HTTPException(status_code=422, detail="Die Ergebniskategorie gehoert nicht zu diesem Projekt.")
    if not cat.is_result:
        raise HTTPException(status_code=422, detail=f"'{cat.name}' ist keine Ergebniskategorie.")
    errors = condition_errors(db, project_id, payload.condition)
    if errors:
        raise HTTPException(status_code=422, detail={
            "code": "oracle_condition_invalid",
            "detail": "Die Bedingung ist ungueltig: " + "; ".join(errors),
            "errors": errors,
        })


def _stamp(rule: models.OracleRule, user) -> None:
    rule.last_modified_by = getattr(user, "id", None)
    rule.last_modified_at = datetime.now(timezone.utc)


@router.get("/projects/{project_id}/oracle-rules", response_model=List[schemas.OracleRuleRead])
def list_oracle_rules(project_id: int, db: Session = Depends(get_db)):
    _project_or_404(db, project_id)
    rules = (db.query(models.OracleRule)
             .filter(models.OracleRule.project_id == project_id)
             .order_by(models.OracleRule.order_index, models.OracleRule.id).all())
    return [_to_read(r) for r in rules]


@router.post("/projects/{project_id}/oracle-rules", response_model=schemas.OracleRuleRead, status_code=201)
def create_oracle_rule(project_id: int, payload: schemas.OracleRuleWrite, db: Session = Depends(get_db),
                       current_user=Depends(require_writer)):
    _project_or_404(db, project_id)
    _check(db, project_id, payload)
    last = db.query(func.max(models.OracleRule.order_index)).filter(
        models.OracleRule.project_id == project_id).scalar()
    rule = models.OracleRule(
        project_id=project_id,
        name=payload.name,
        order_index=(last + 1) if last is not None else 0,
        condition_json=json.dumps(payload.condition, ensure_ascii=False) if payload.condition is not None else None,
        result_category_id=payload.result_category_id,
        result_value=payload.result_value,
        is_valid=True,
    )
    _stamp(rule, current_user)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return _to_read(rule)


@router.put("/projects/{project_id}/oracle-rules/order", response_model=List[schemas.OracleRuleRead])
def reorder_oracle_rules(project_id: int, payload: schemas.OracleRuleOrder, db: Session = Depends(get_db),
                         current_user=Depends(require_writer)):
    _project_or_404(db, project_id)
    rules = {r.id: r for r in db.query(models.OracleRule).filter(models.OracleRule.project_id == project_id)}
    if sorted(payload.ids) != sorted(rules):
        raise HTTPException(status_code=422, detail="Die Reihenfolge muss alle Orakel-Regeln des Projekts genau einmal enthalten.")
    for index, rid in enumerate(payload.ids):
        rules[rid].order_index = index
    db.commit()
    return [_to_read(rules[rid]) for rid in payload.ids]


@router.put("/projects/{project_id}/oracle-rules/{oracle_rule_id}", response_model=schemas.OracleRuleRead)
def update_oracle_rule(project_id: int, oracle_rule_id: int, payload: schemas.OracleRuleWrite,
                       db: Session = Depends(get_db), current_user=Depends(require_writer)):
    rule = _rule_or_404(db, project_id, oracle_rule_id)
    _check(db, project_id, payload)
    rule.name = payload.name
    rule.condition_json = json.dumps(payload.condition, ensure_ascii=False) if payload.condition is not None else None
    rule.result_category_id = payload.result_category_id
    rule.result_value = payload.result_value
    rule.is_valid = True  # geprueft: alle Verweise gehoeren zum Projekt
    _stamp(rule, current_user)
    db.commit()
    db.refresh(rule)
    return _to_read(rule)


@router.delete("/projects/{project_id}/oracle-rules/{oracle_rule_id}", status_code=204,
               dependencies=[Depends(require_writer)])
def delete_oracle_rule(project_id: int, oracle_rule_id: int, db: Session = Depends(get_db)):
    rule = _rule_or_404(db, project_id, oracle_rule_id)
    # Ergebniszellen behalten ihren Wert; nur der Verweis auf die Regel entfaellt.
    db.query(models.TestCaseValue).filter(models.TestCaseValue.oracle_rule_id == rule.id).update(
        {models.TestCaseValue.oracle_rule_id: None}, synchronize_session=False)
    db.delete(rule)
    db.commit()


@router.post("/projects/{project_id}/oracle-rules/from-rule/{rule_id}", response_model=schemas.OracleRuleRead,
             status_code=201)
def convert_dependency_rule(project_id: int, rule_id: int, db: Session = Depends(get_db),
                            current_user=Depends(require_writer)):
    """Abhaengigkeitsregel „WENN A = x DANN Ergebnis = y“ in eine Orakel-Regel umwandeln.

    Die klassische Regel wird dabei entfernt, damit nicht zwei Mechanismen dasselbe Ergebnis setzen.
    """
    old = db.get(models.Rule, rule_id)
    if old is None or old.project_id != project_id:
        raise HTTPException(status_code=404, detail="Regel nicht gefunden")
    then_cat = db.get(models.Category, old.then_category_id) if old.then_category_id else None
    if old.type != "dependency" or then_cat is None or not then_cat.is_result:
        raise HTTPException(status_code=422, detail="Nur Abhaengigkeitsregeln mit einer Ergebniskategorie im DANN lassen sich umwandeln.")
    if_value = (db.query(models.Value)
                .filter(models.Value.category_id == old.if_category_id, models.Value.value == old.if_value)
                .order_by(models.Value.id).first())
    if if_value is None or not (old.then_value or "").strip():
        raise HTTPException(status_code=422, detail="Die Regel verweist auf einen Wert, den es nicht mehr gibt.")
    if_cat = db.get(models.Category, old.if_category_id)
    payload = schemas.OracleRuleWrite(
        name=f"{if_cat.name} = {old.if_value} → {then_cat.name}"[:300],
        condition={"op": "eq", "category_id": old.if_category_id, "value_id": if_value.id},
        result_category_id=then_cat.id,
        result_value=old.then_value,
    )
    rule = create_oracle_rule(project_id, payload, db=db, current_user=current_user)
    db.delete(old)
    db.commit()
    return rule


@router.post("/projects/{project_id}/generations/{generation_id}/apply-oracle",
             response_model=schemas.OracleApplyResult)
def apply_oracle(project_id: int, generation_id: int, db: Session = Depends(get_db),
                 current_user=Depends(require_writer)):
    """Ergebnisse einer Generierung neu berechnen; von Hand eingetragene Werte bleiben."""
    gen = db.get(models.Generation, generation_id)
    if gen is None or gen.project_id != project_id:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    if gen.strategy == "decision_table":
        raise HTTPException(status_code=422, detail="Generierungen aus der Entscheidungstabelle haben eigene Wirkungen.")
    stats = apply_to_generation(db, gen)
    db.commit()
    return schemas.OracleApplyResult(**stats.__dict__)


@router.get("/projects/{project_id}/generations/{generation_id}/oracle-check",
            response_model=schemas.OracleCheckResult)
def check_oracle(project_id: int, generation_id: int, db: Session = Depends(get_db)):
    """Testfaelle ohne Ergebnis, widerspruechliche Regeln, abweichende Handeintraege und veraltete Werte."""
    gen = db.get(models.Generation, generation_id)
    if gen is None or gen.project_id != project_id:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    if gen.strategy == "decision_table":
        raise HTTPException(status_code=422, detail="Generierungen aus der Entscheidungstabelle haben eigene Wirkungen.")
    res = check_generation(db, gen)
    return schemas.OracleCheckResult(testcases=res.testcases, counts=res.counts(),
                                     issues=res.issues, invalid_rules=res.invalid_rules)
