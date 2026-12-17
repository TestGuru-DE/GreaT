"""Wertreferenzierung: offene Wertaenderungen anzeigen, in Testfaelle uebernehmen, zuruecknehmen.

Wird ein Kategorie-Wert umbenannt, bleiben die Testfaelle zunaechst unveraendert. Die betroffenen
Testfall-Werte sind ueber ihre Verknuepfung (value_id) als "offene Wertaenderung" erkennbar und
werden erst nach Rueckfrage uebernommen (auch bei mehreren Aenderungen einzeln auswaehlbar).
"""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import models, value_references
from ..api_types import DbId
from ..auth_deps import require_api_capable, require_writer
from ..database import get_db
from ..project_access import project_access
from .api_projects import _generation_display_name

router = APIRouter(tags=["Wertreferenzierung"], dependencies=[Depends(require_api_capable), Depends(project_access)])


class ValueUpdateGeneration(BaseModel):
    id: int
    name: str
    testcases: int


class ValueUpdateItem(BaseModel):
    value_id: int
    category_id: int
    category_name: Optional[str] = None
    old_value: str
    new_value: str
    testcases: int
    generations: List[ValueUpdateGeneration]


class ValueUpdateList(BaseModel):
    items: List[ValueUpdateItem]


class ValueUpdateSelection(BaseModel):
    value_id: DbId
    old_value: str = Field(max_length=500)
    # None oder leer = alle Generierungen mit dieser offenen Aenderung
    generation_ids: Optional[List[DbId]] = Field(default=None, max_length=1000)


class ValueUpdateApply(BaseModel):
    items: List[ValueUpdateSelection] = Field(min_length=1, max_length=1000)


class ValueUpdateApplyResult(BaseModel):
    change_set_id: Optional[int] = None
    updated: int
    generations: List[int]


class ValueUpdateRevertResult(BaseModel):
    reverted: int
    skipped: int


def _project(db: Session, pid: int) -> models.Project:
    project = db.get(models.Project, pid)
    if project is None:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    return project


@router.get("/projects/{pid}/value-updates", response_model=ValueUpdateList)
def list_value_updates(pid: DbId, db: Session = Depends(get_db)):
    """Offene Wertaenderungen: Testfall-Werte, deren verknuepfter Kategorie-Wert anders heisst."""
    _project(db, pid)
    return {"items": value_references.open_updates(db, pid, _generation_display_name)}


@router.post("/projects/{pid}/value-updates/apply", response_model=ValueUpdateApplyResult,
             dependencies=[Depends(require_writer)])
def apply_value_updates(pid: DbId, payload: ValueUpdateApply, db: Session = Depends(get_db),
                        current_user=Depends(require_writer)):
    """Ausgewaehlte offene Wertaenderungen in die Testfaelle uebernehmen (ruecknehmbar)."""
    _project(db, pid)
    try:
        result = value_references.apply_updates(db, pid, [i.model_dump() for i in payload.items],
                                                getattr(current_user, "id", None))
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail="Wert nicht gefunden") from exc
    db.commit()
    return result


@router.post("/projects/{pid}/value-updates/change-sets/{csid}/revert", response_model=ValueUpdateRevertResult,
             dependencies=[Depends(require_writer)])
def revert_value_updates(pid: DbId, csid: DbId, db: Session = Depends(get_db),
                         current_user=Depends(require_writer)):
    """Uebernahme zuruecknehmen; danach sind die Aenderungen wieder offen."""
    _project(db, pid)
    try:
        result = value_references.revert_change_set(db, pid, csid, getattr(current_user, "id", None))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Aenderung nicht gefunden") from exc
    except value_references.AlreadyReverted as exc:
        raise HTTPException(status_code=409, detail="Die Aenderung wurde bereits zurueckgenommen") from exc
    db.commit()
    return result
