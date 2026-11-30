"""REQ-5000/5003/5005/5012/5018/5021: Entscheidungstabelle API"""
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth_deps import get_current_user, require_writer, require_api_capable
from ..project_access import project_access
from ..database import get_db
from ..api_types import DbId
from ..models import Category, Project
from ..models.decision_table_constraint import DecisionTableConstraint
from ..models.auth import User
from ..services_decision_table import (
    apply_constraints,
    apply_effect_priorities,
    calculate_checksum,
    collapse_rules,
    detect_contradictions,
    detect_gaps,
    generate_cause_effect_graph,
    generate_decision_table,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/decision-table", tags=["decision-table"], dependencies=[Depends(project_access)])


class DecisionTableGenerateRequest(BaseModel):
    """Request-Payload fuer die Entscheidungstabelle-Generierung."""

    project_id: DbId
    constraints: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Optionale Constraints (REQ-5007-5011)",
    )
    priorities: Optional[Dict[str, int]] = Field(
        default=None,
        description="REQ-5021: Optionale Prioritaeten fuer Wirkungen (effect_id -> priority, 1=hoechst)",
    )
    effect_mode: str = Field(
        default="binary",
        description="REQ-5016: 'binary' (X/-) oder 'text' (Werte aus Wirkung-Kategorie)",
    )
    enable_override: bool = Field(
        default=False,
        description="REQ-5021: Wenn True, Don't Care Reduktion ('-' statt None)",
    )


class ConstraintCreateRequest(BaseModel):
    """REQ-5012: Request-Payload fuer Constraint-Erstellung."""

    project_id: DbId
    constraint_type: str
    targets: Any  # list fuer E/O/I, dict fuer R/M
    description: Optional[str] = None


@router.post("/generate")
def generate_decision_table_endpoint(
    payload: DecisionTableGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
) -> Dict[str, Any]:
    """Generiert eine Entscheidungstabelle fuer ein Projekt.

    REQ-5000: Button "Entscheidungstabelle"
    REQ-5003: Layout (Ursachen oben, Wirkungen unten)
    REQ-5004: Boolean-Werte (Y/N)
    REQ-5005: Automatische Regelgenerierung
    REQ-5012: Persistente Constraints werden automatisch geladen
    """
    # Pruefe ob Projekt existiert und User Zugriff hat
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    # Generiere Tabelle
    # REQ-5016: effect_mode wird an generate_decision_table uebergeben
    result = generate_decision_table(db, payload.project_id, effect_mode=payload.effect_mode)

    # REQ-5012: Lade persistente Constraints (wenn kein Override)
    constraints_to_apply: Optional[List[Dict[str, Any]]] = None
    if payload.constraints:
        # Override: benutzeruebergabe hat Vorrang
        constraints_to_apply = payload.constraints
    else:
        # Lade persistente Constraints aus der Datenbank
        db_constraints = (
            db.query(DecisionTableConstraint)
            .filter(DecisionTableConstraint.project_id == payload.project_id)
            .all()
        )
        if db_constraints:
            constraints_to_apply = []
            for c in db_constraints:
                ctype = c.constraint_type
                if ctype in ("E", "O", "I"):
                    constraints_to_apply.append({
                        "type": ctype,
                        "causes": c.targets,
                    })
                elif ctype in ("R", "M"):
                    constraints_to_apply.append({
                        "type": ctype,
                        "from": c.targets.get("from"),
                        "to": c.targets.get("to"),
                    })

    # Wende Constraints an (falls vorhanden)
    if constraints_to_apply and "rules" in result and result["rules"]:
        result["rules"] = apply_constraints(result["rules"], constraints_to_apply)
        result["rules_after_constraints"] = len(result["rules"])

    # REQ-5021: Wende Prioritaeten an (opt-in)
    if payload.priorities and "rules" in result and result["rules"]:
        # Konvertiere string-keys (aus JSON) zurueck zu int
        int_priorities: Dict[int, int] = {}
        for k, v in payload.priorities.items():
            try:
                int_priorities[int(k)] = v
            except (ValueError, TypeError):
                logger.warning(
                    "REQ-5021: Ungueltiger Prioritaetsschlussel '%s', uebersprungen", k
                )
        result["rules"] = apply_effect_priorities(
            result["rules"],
            result.get("effects", []),
            int_priorities,
            enable_override=payload.enable_override,
        )

    return result


@router.get("/categories/{project_id}")
def get_decision_table_categories(
    project_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
) -> Dict[str, Any]:
    """REQ-5000/5002: Hole Ursache- und Wirkungskategorien fuer ein Projekt."""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    causes = (
        db.query(Category)
        .filter(
            Category.project_id == project_id,
            Category.category_type == "cause",
        )
        .order_by(Category.order_index, Category.id)
        .all()
    )

    effects = (
        db.query(Category)
        .filter(
            Category.project_id == project_id,
            Category.category_type == "effect",
        )
        .order_by(Category.order_index, Category.id)
        .all()
    )

    return {
        "causes": [{"id": c.id, "name": c.name} for c in causes],
        "effects": [{"id": e.id, "name": e.name} for e in effects],
        "can_generate": len(causes) > 0 and len(effects) > 0,
    }


# =============================================================================
# REQ-5018: Cause-Effect-Graph Endpoint
# =============================================================================

@router.get("/graph/{project_id}")
def get_cause_effect_graph_endpoint(
    project_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
) -> Dict[str, Any]:
    """REQ-5018: Cause-Effect-Graph-Daten fuer Visualisierung."""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    return generate_cause_effect_graph(db, project_id)


# =============================================================================
# REQ-5012: Constraint CRUD Endpoints
# =============================================================================

@router.get("/constraints/{project_id}")
def get_constraints(
    project_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
) -> List[Dict[str, Any]]:
    """REQ-5012: Alle Constraints eines Projekts abrufen."""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    constraints = (
        db.query(DecisionTableConstraint)
        .filter(DecisionTableConstraint.project_id == project_id)
        .all()
    )
    return [
        {
            "id": c.id,
            "type": c.constraint_type,
            "targets": c.targets,
            "description": c.description,
        }
        for c in constraints
    ]


@router.post("/constraints")
def create_constraint(
    payload: ConstraintCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
) -> Dict[str, Any]:
    """REQ-5012: Neuen Constraint erstellen."""
    # Pruefe ob Projekt existiert
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    # Validierung des Constraint-Typs
    if payload.constraint_type not in ("E", "O", "I", "R", "M"):
        raise HTTPException(
            status_code=400,
            detail="Ungueltiger Constraint-Typ. Gueltige Typen: E, O, I, R, M",
        )

    # Validierung der Targets je nach Typ
    if payload.constraint_type in ("E", "O", "I"):
        if not isinstance(payload.targets, list) or len(payload.targets) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"Constraint '{payload.constraint_type}' benoetigt mindestens 2 Ursachen als Liste",
            )
    elif payload.constraint_type in ("R", "M"):
        if not isinstance(payload.targets, dict):
            raise HTTPException(
                status_code=400,
                detail=f"Constraint '{payload.constraint_type}' benoetigt ein Dict mit 'from' und 'to'",
            )
        if "from" not in payload.targets or "to" not in payload.targets:
            raise HTTPException(
                status_code=400,
                detail=f"Constraint '{payload.constraint_type}' benoetigt 'from' und 'to' im targets-Objekt",
            )

    constraint = DecisionTableConstraint(
        project_id=payload.project_id,
        constraint_type=payload.constraint_type,
        targets=payload.targets,
        description=payload.description,
    )
    db.add(constraint)
    db.commit()
    db.refresh(constraint)

    return {
        "id": constraint.id,
        "type": constraint.constraint_type,
        "targets": constraint.targets,
        "description": constraint.description,
    }


@router.delete("/constraints/{constraint_id}")
def delete_constraint(
    constraint_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
) -> Dict[str, str]:
    """REQ-5012: Constraint loeschen."""
    constraint = db.get(DecisionTableConstraint, constraint_id)
    if not constraint:
        raise HTTPException(status_code=404, detail="Constraint nicht gefunden")

    db.delete(constraint)
    db.commit()

    return {"message": "Constraint geloescht"}


# =============================================================================
# REQ-5013/5014/5019/5020: Optimization Endpoints
# =============================================================================

class CollapseRequest(BaseModel):
    """Request-Payload fuer Collapsing."""
    project_id: DbId


class ValidateRequest(BaseModel):
    """Request-Payload fuer Validierung."""
    project_id: DbId


@router.post("/collapse")
def collapse_decision_table_endpoint(
    payload: CollapseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
) -> Dict[str, Any]:
    """REQ-5013: Collapsing anwenden.

    Fasst redundante Regeln automatisch zusammen.
    """
    # Pruefe ob Projekt existiert
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    # Generiere Tabelle
    result = generate_decision_table(db, payload.project_id)
    if "rules" not in result or not result["rules"]:
        result["collapsed_count"] = 0
        return result

    rules, reduced = collapse_rules(result["rules"])
    result["rules"] = rules
    result["collapsed_count"] = reduced
    result["total_rules"] = len(rules)

    return result


@router.post("/validate")
def validate_decision_table_endpoint(
    payload: ValidateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
) -> Dict[str, Any]:
    """REQ-5014/5019/5020: Checksum + Widerspruch + Luecken.

    Fuehrt eine vollstaendige Validierung der Entscheidungstabelle durch.
    """
    # Pruefe ob Projekt existiert
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    # Generiere Tabelle
    result = generate_decision_table(db, payload.project_id)
    if "rules" not in result or not result["rules"]:
        result["checksum"] = None
        result["contradictions"] = []
        result["gaps"] = []
        return result

    num_causes = len(result.get("causes", []))

    # REQ-5014: Checksum
    result["checksum"] = calculate_checksum(result["rules"], num_causes)

    # REQ-5019: Widersprueche
    result["contradictions"] = detect_contradictions(result["rules"])

    # REQ-5020: Luecken
    result["gaps"] = detect_gaps(result["rules"], num_causes)

    return result

# ---------------------------------------------------------------------------
# Gespeicherte Tabelle, Uebernahme in Testfaelle, Export
# ---------------------------------------------------------------------------

class DecisionTableStateRequest(BaseModel):
    """Komplette Tabelle zum Speichern (ersetzt die bisherige)."""
    effect_mode: str = "binary"
    rules: List[Dict[str, Any]] = Field(default_factory=list, max_length=100000)


def _project_or_404(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    return project


@router.get("/state/{project_id}")
def get_decision_table_state(
    project_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
) -> Dict[str, Any]:
    """Gespeicherte Entscheidungstabelle mit aktuellen Ursachen und Wirkungen."""
    from ..services_decision_table_state import load_state

    _project_or_404(db, project_id)
    return load_state(db, project_id)


@router.put("/state/{project_id}")
def put_decision_table_state(
    project_id: DbId,
    payload: DecisionTableStateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
) -> Dict[str, Any]:
    """Speichert die Entscheidungstabelle (Regeln, Ursachen- und Wirkungswerte)."""
    from ..services_decision_table_state import save_state

    _project_or_404(db, project_id)
    return save_state(db, project_id, payload.rules, payload.effect_mode)


@router.post("/testcases/{project_id}")
def decision_table_to_testcases(
    project_id: DbId,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
) -> Dict[str, Any]:
    """Uebernimmt die gespeicherte Tabelle als Generierung (ein Testfall je Regel).

    Danach stehen alle Exportformate der Generierung zur Verfuegung.
    """
    from ..i18n.server_messages import detect_language
    from ..services_decision_table_state import create_generation

    _project_or_404(db, project_id)
    generation = create_generation(db, project_id, detect_language(request.headers.get("accept-language")))
    return {"generation_id": generation.id, "count": len(generation.testcases), "name": generation.name}


@router.get("/export/{project_id}/{fmt}")
def export_decision_table(
    project_id: DbId,
    fmt: str,
    request: Request,
    lang: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
):
    """Entscheidungstabelle als Datei: csv, xlsx oder markdown (Regeln als Spalten)."""
    from fastapi.responses import Response
    from urllib.parse import quote

    from ..i18n.server_messages import detect_language
    from ..services_decision_table_state import matrix, render_matrix

    project = _project_or_404(db, project_id)
    language = lang if lang in ("de", "en") else detect_language(request.headers.get("accept-language"))
    content, media_type, extension = render_matrix(matrix(db, project_id, language), fmt)
    stem = "Entscheidungstabelle" if language == "de" else "decision-table"
    filename = f"{project.name} - {stem}{extension}"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
