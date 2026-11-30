"""REQ-4023: Projektfreigaben (Mitglieder eines Projekts).

Lese- und Schreibrechte prueft die Router-Abhaengigkeit `project_access`:
Mitglieder sehen die Liste, Mitglieder mit Freigabe "editor" (und Admins) aendern sie.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..project_access import project_access
from ..api_types import DbId
from ..models.project_membership import ProjectMembership
from ..models.auth import User
from ..auth_deps import require_api_capable, require_writer
from ..models import Project
from ..schemas import ProjectMemberRead, AddProjectMemberRequest

router = APIRouter(prefix="/api/sharing", tags=["sharing"], dependencies=[Depends(project_access)])


class ShareableUser(BaseModel):
    id: int
    username: str
    role: str


class UpdateMemberRequest(BaseModel):
    role: Literal["editor", "viewer"]


def _read(m: ProjectMembership) -> ProjectMemberRead:
    return ProjectMemberRead(user_id=m.user_id, username=m.user.username if m.user else None, role=m.role)


def _project(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    return project


def _membership(db: Session, project_id: int, user_id: int) -> ProjectMembership:
    m = db.query(ProjectMembership).filter(
        ProjectMembership.project_id == project_id, ProjectMembership.user_id == user_id
    ).first()
    if not m:
        raise HTTPException(status_code=404, detail="Mitgliedschaft nicht gefunden.")
    return m


@router.get("/users", response_model=list[ShareableUser])
def list_shareable_users(db: Session = Depends(get_db), current_user: User = Depends(require_writer)):
    """Aktive Nutzer zur Auswahl beim Freigeben (nur Name und Rolle)."""
    users = db.query(User).filter(User.is_active == True).order_by(User.username).all()  # noqa: E712
    return [ShareableUser(id=u.id, username=u.username, role=u.role) for u in users]


@router.get("/project/{project_id}/members", response_model=list[ProjectMemberRead])
def get_project_members(project_id: DbId, db: Session = Depends(get_db),
                        current_user: User = Depends(require_api_capable)):
    """Mitglieder eines Projekts."""
    _project(db, project_id)
    members = db.query(ProjectMembership).filter(ProjectMembership.project_id == project_id).all()
    return sorted((_read(m) for m in members), key=lambda m: (m.username or "").lower())


@router.post("/project/{project_id}/members", status_code=201, response_model=ProjectMemberRead)
def add_project_member(project_id: DbId, payload: AddProjectMemberRequest, db: Session = Depends(get_db),
                       current_user: User = Depends(require_writer)):
    """Mitglied hinzufuegen."""
    _project(db, project_id)
    target = db.get(User, payload.user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Nutzer nicht gefunden.")
    exists = db.query(ProjectMembership).filter(
        ProjectMembership.project_id == project_id, ProjectMembership.user_id == payload.user_id
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="Nutzer ist bereits Mitglied dieses Projekts.")
    membership = ProjectMembership(project_id=project_id, user_id=payload.user_id, role=payload.role)
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return _read(membership)


@router.patch("/project/{project_id}/members/{user_id}", response_model=ProjectMemberRead)
def update_project_member(project_id: DbId, user_id: DbId, payload: UpdateMemberRequest,
                          db: Session = Depends(get_db), current_user: User = Depends(require_writer)):
    """Rolle einer Freigabe aendern (editor/viewer)."""
    _project(db, project_id)
    m = _membership(db, project_id, user_id)
    m.role = payload.role
    db.commit()
    db.refresh(m)
    return _read(m)


@router.delete("/project/{project_id}/members/{user_id}")
def remove_project_member(project_id: DbId, user_id: DbId, db: Session = Depends(get_db),
                          current_user: User = Depends(require_writer)):
    """Mitglied entfernen."""
    _project(db, project_id)
    db.delete(_membership(db, project_id, user_id))
    db.commit()
    return {"ok": True, "user_id": user_id}
