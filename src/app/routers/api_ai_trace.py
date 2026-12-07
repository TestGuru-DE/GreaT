"""Herkunft uebernommener Projektelemente aus der Anforderungs-Analyse (Rueckverfolgbarkeit).

GET /api/projects/{project_id}/ai-traces: alle Herkunftseintraege eines Projekts mit aktuellem
Elementnamen. Geloeschte Elemente bleiben als "exists": false sichtbar; ist die Analyse geloescht,
bleiben Titel, Anforderung und Zitat als Momentaufnahme erhalten.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models
from ..auth_deps import get_current_user
from ..database import get_db
from ..models.ai import AiRun, AiTrace
from ..models.decision_table_constraint import DecisionTableConstraint
from ..project_access import project_access

router = APIRouter(prefix="/api/projects", tags=["ai-trace"],
                   dependencies=[Depends(get_current_user), Depends(project_access)])

_MODELS = {"category": models.Category, "value": models.Value, "constraint": models.Constraint,
           "dt_constraint": DecisionTableConstraint}


def _current_name(db: Session, t: AiTrace):
    model = _MODELS.get(t.element_type)
    if model is None or t.element_id is None:
        return None
    obj = db.get(model, t.element_id)
    if obj is None:
        return None
    if t.element_type == "value":
        return f"{obj.category.name} = {obj.value}" if obj.category.project_id == t.project_id else None
    if t.element_type == "dt_constraint":
        return (obj.description or t.element_name) if obj.project_id == t.project_id else None
    return obj.name if obj.project_id == t.project_id else None


@router.get("/{project_id}/ai-traces")
def list_traces(project_id: int, db: Session = Depends(get_db)) -> list:
    from ..routers.api_ai_analysis import _err

    if db.get(models.Project, project_id) is None:
        raise _err(404, "project_not_found")
    out = []
    for t in db.query(AiTrace).filter(AiTrace.project_id == project_id).order_by(AiTrace.id):
        current = _current_name(db, t)
        run_ok = t.run_id is not None and db.get(AiRun, t.run_id) is not None
        out.append({
            "id": t.id, "element_type": t.element_type, "element_id": t.element_id,
            "element_name": current or t.element_name,
            "exists": current is not None if t.element_type != "dt_rule" else True,
            "analysis_id": t.analysis_id, "analysis_title": t.analysis_title,
            "run_id": t.run_id if run_ok and t.analysis_id is not None else None,
            "requirement_title": t.requirement_title, "source_quote": t.source_quote, "note": t.note,
            "created_by_name": t.created_by_name,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        })
    return out
