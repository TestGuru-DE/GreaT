"""Projektgruppen: fassen zusammengehoerige Projekte zusammen (z. B. alle Projekte einer User Story).

Eine Gruppe hat keine eigenen Rechte. Sichtbar ist sie fuer Admins, fuer ihren Ersteller und fuer alle,
die mindestens ein Projekt der Gruppe sehen. Projekte bleiben eigenstaendig; eine Gruppe aufzuloesen
loescht keine Projekte.

- GET    /api/project-groups                 Gruppen mit sichtbaren Projekten
- POST   /api/project-groups                 Gruppe anlegen
- PUT    /api/project-groups/{group_id}           Gruppe umbenennen
- DELETE /api/project-groups/{group_id}           Gruppe aufloesen (Projekte bleiben)
- POST   /api/project-groups/assign          Projekte einer Gruppe zuordnen oder herausnehmen
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models
from ..api_types import DbId
from ..auth_deps import require_api_capable, require_writer
from ..database import get_db
from ..name_validation import reject_control_chars
from ..project_access import accessible_project_ids, can_write, is_admin

router = APIRouter(prefix="/project-groups", tags=["project-groups"])


class GroupIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = reject_control_chars(v.strip())
        if not v:
            raise ValueError("Name darf nicht leer sein")
        return v


class AssignIn(BaseModel):
    project_ids: List[int] = Field(min_length=1, max_length=500)
    group_id: Optional[int] = None   # None: aus der Gruppe nehmen


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code})


def find_group(db: Session, name: str, exclude_id: Optional[int] = None) -> Optional[models.ProjectGroup]:
    q = db.query(models.ProjectGroup).filter(func.lower(models.ProjectGroup.name) == name.strip().lower())
    if exclude_id is not None:
        q = q.filter(models.ProjectGroup.id != exclude_id)
    return q.first()


def get_or_create_group(db: Session, name: str, user_id: Optional[int] = None) -> models.ProjectGroup:
    """Gruppe mit diesem Namen (ohne Gross/Klein) holen oder anlegen."""
    g = find_group(db, name)
    if g is None:
        g = models.ProjectGroup(name=name.strip()[:200], created_by=user_id)
        db.add(g)
        db.flush()
    return g


def _visible(db: Session, user) -> List[tuple]:
    allowed = accessible_project_ids(db, user)
    out = []
    for g in db.query(models.ProjectGroup).order_by(func.lower(models.ProjectGroup.name)).all():
        pids = [p.id for p in g.projects if allowed is None or p.id in allowed]
        if allowed is None or pids or g.created_by == user.id:
            out.append((g, pids))
    return out


def _out(g: models.ProjectGroup, pids: List[int]) -> dict:
    return {"id": g.id, "name": g.name, "project_ids": pids, "created_by": g.created_by}


def _get(db: Session, gid: int, user) -> tuple:
    for g, pids in _visible(db, user):
        if g.id == gid:
            return g, pids
    raise _err(404, "group_not_found")


def _check_write_all(db: Session, g: models.ProjectGroup, user) -> None:
    """Aendern darf, wer die Gruppe angelegt hat oder alle ihre Projekte bearbeiten darf (Admins immer)."""
    if is_admin(user) or g.created_by == user.id:
        return
    if not all(can_write(db, p.id, user) for p in g.projects):
        raise _err(403, "group_forbidden")


@router.get("")
def list_groups(db: Session = Depends(get_db), user=Depends(require_api_capable)) -> list:
    return [_out(g, pids) for g, pids in _visible(db, user)]


@router.post("", status_code=201)
def create_group(payload: GroupIn, db: Session = Depends(get_db), user=Depends(require_writer)) -> dict:
    if find_group(db, payload.name):
        raise _err(409, "group_exists")
    g = models.ProjectGroup(name=payload.name, created_by=user.id)
    db.add(g)
    db.commit()
    return _out(g, [])


@router.put("/{group_id}")
def rename_group(group_id: DbId, payload: GroupIn, db: Session = Depends(get_db), user=Depends(require_writer)) -> dict:
    g, pids = _get(db, group_id, user)
    _check_write_all(db, g, user)
    if find_group(db, payload.name, exclude_id=g.id):
        raise _err(409, "group_exists")
    g.name = payload.name
    db.commit()
    return _out(g, pids)


@router.delete("/{group_id}", status_code=204)
def delete_group(group_id: DbId, db: Session = Depends(get_db), user=Depends(require_writer)) -> None:
    g, _ = _get(db, group_id, user)
    _check_write_all(db, g, user)
    for p in g.projects:
        p.group_id = None
    db.delete(g)
    db.commit()


@router.post("/assign")
def assign(payload: AssignIn, db: Session = Depends(get_db), user=Depends(require_writer)) -> dict:
    g = None
    if payload.group_id is not None:
        g, _ = _get(db, payload.group_id, user)
    projects = []
    for pid in dict.fromkeys(payload.project_ids):
        p = db.get(models.Project, pid)
        if p is None:
            raise _err(404, "project_not_found")
        if not can_write(db, pid, user):
            raise _err(403, "project_forbidden")
        projects.append(p)
    now = datetime.now(timezone.utc)
    for p in projects:
        p.group_id = g.id if g else None
        p.last_modified_by, p.last_modified_at = user.id, now
    db.commit()
    return {"group_id": g.id if g else None, "project_ids": [p.id for p in projects]}
