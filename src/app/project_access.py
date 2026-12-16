"""Projektfreigaben durchsetzen (REQ-4023).

Regeln:
- Admins sehen und aendern alle Projekte.
- Alle anderen sehen nur Projekte, fuer die sie eine Freigabe (ProjectMembership) haben.
- Aendern duerfen nur Nutzer mit Schreibrolle (admin/editor) UND Freigabe-Rolle "editor".
- Wer ein Projekt anlegt, erhaelt automatisch die Freigabe "editor".

Die Abhaengigkeit `project_access` haengt an allen projektbezogenen Routern. Sie ermittelt das Projekt
aus den Pfadparametern (pid, cid, gid, ...) bzw. bei einigen Endpunkten aus dem JSON-Body
(`project_id`) und prueft die Freigabe. Nicht eindeutig lesbare IDs: 422.
Ohne Freigabe: 404 (Existenz wird nicht verraten); mit Lese-Freigabe bei aendernden Anfragen: 403.
"""
from __future__ import annotations

import json
import re
from typing import Iterable, Optional

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from . import models
from .auth_deps import get_current_user
from .database import get_db
from .models.auth import User
from .models.decision_table_constraint import DecisionTableConstraint
from .models.project_membership import ProjectMembership
from .models.seed import SeedSet

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
WRITER_ROLES = {"admin", "editor"}
# Pfade, deren gleichnamige Parameter NICHT auf Projekte verweisen (globale Datenklassen)
_GLOBAL_PREFIXES = ("/api/dataclasses", "/api/v1/dataclasses", "/api/datanodes", "/api/v1/datanodes")
# Endpunkte, die die Projekt-ID im JSON-Body tragen
_BODY_PROJECT_PATHS = ("/decision-table/generate", "/decision-table/constraints", "/decision-table/collapse",
                       "/decision-table/validate")
# Fachliche Lese-Operationen per POST (pruefen/berechnen, aendern nichts)
_READ_ONLY_POSTS = ("/testcases/check", "/constraints/validate", "/model/preview",
                    "/decision-table/generate", "/decision-table/validate", "/decision-table/collapse")


# Archivierte Projekte sind schreibgeschuetzt; erlaubt bleiben Wiederherstellen und endgueltiges Loeschen
_ARCHIVE_EXEMPT_RE = re.compile(r"/projects/\d+(/archive|/unarchive)?$")


def _archive_exempt(method: str, path: str) -> bool:
    match = _ARCHIVE_EXEMPT_RE.search(path)
    if match is None:
        return False
    return method == "DELETE" if match.group(1) is None else method == "POST"


def is_admin(user: User) -> bool:
    return user.role == "admin"


def membership(db: Session, project_id: int, user: User) -> Optional[ProjectMembership]:
    return db.query(ProjectMembership).filter(
        ProjectMembership.project_id == project_id, ProjectMembership.user_id == user.id
    ).first()


def can_read(db: Session, project_id: int, user: User) -> bool:
    return is_admin(user) or membership(db, project_id, user) is not None


def can_write(db: Session, project_id: int, user: User) -> bool:
    if is_admin(user):
        return True
    if user.role not in WRITER_ROLES:
        return False
    m = membership(db, project_id, user)
    return m is not None and m.role == "editor"


def accessible_project_ids(db: Session, user: User) -> Optional[set[int]]:
    """None = alle Projekte (Admin), sonst die freigegebenen IDs."""
    if is_admin(user):
        return None
    rows = db.query(ProjectMembership.project_id).filter(ProjectMembership.user_id == user.id).all()
    return {r[0] for r in rows}


def grant(db: Session, project_id: int, user_id: int, role: str = "editor") -> None:
    """Freigabe anlegen (vorhandene bleibt unveraendert)."""
    exists = db.query(ProjectMembership).filter(
        ProjectMembership.project_id == project_id, ProjectMembership.user_id == user_id
    ).first()
    if exists is None:
        db.add(ProjectMembership(project_id=project_id, user_id=user_id, role=role))


def default_role_for(user: User) -> str:
    return "editor" if user.role in WRITER_ROLES else "viewer"


def share_with_all_users(db: Session, project_ids: Iterable[int]) -> None:
    """Projekte allen aktiven Nutzern freigeben (Beispiele, Migration bestehender Projekte)."""
    users = db.query(User).all()
    for pid in project_ids:
        for u in users:
            if not is_admin(u):
                grant(db, pid, u.id, default_role_for(u))


_ID_RE = re.compile(r"[0-9]{1,19}")


def _parse_id(value) -> int:
    """Datenbank-ID aus Pfad oder Body: nur Ziffernfolgen und ganze Zahlen.

    Alles andere wird mit 422 abgewiesen statt uebersprungen: Pydantic liest auch Schreibweisen
    wie "6.0" als 6, die Freigabepruefung wuerde sonst fuer diese Anfragen entfallen.
    """
    if isinstance(value, str) and _ID_RE.fullmatch(value):
        value = int(value)
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise HTTPException(status_code=422, detail="Ungueltige ID")
    return value


def _project_of(db: Session, name: str, value: int, path: str) -> Optional[int]:
    """Projekt-ID zu einem Pfadparameter; None, wenn das Objekt nicht existiert."""
    if name in ("pid", "project_id"):
        return value if db.get(models.Project, value) is not None else None
    if name == "cid":
        obj = db.get(models.Category, value)
        return obj.project_id if obj else None
    if name == "vid":
        obj = db.get(models.Value, value)
        return obj.category.project_id if obj else None
    if name in ("gid", "gen_id"):
        obj = db.get(models.Generation, value)
        return obj.project_id if obj else None
    if name == "tcid":
        obj = db.get(models.TestCase, value)
        return obj.generation.project_id if obj and obj.generation else None
    if name in ("rid", "rule_id"):
        obj = db.get(models.Rule, value)
        return obj.project_id if obj else None
    if name == "oracle_rule_id":
        obj = db.get(models.OracleRule, value)
        return obj.project_id if obj else None
    if name == "ssid":
        obj = db.get(SeedSet, value)
        return obj.project_id if obj else None
    if name == "aid":
        obj = db.get(models.ProjectAttachment, value)
        return obj.project_id if obj else None
    if name == "constraint_id":
        model = DecisionTableConstraint if "/decision-table/" in path else models.Constraint
        obj = db.get(model, value)
        return obj.project_id if obj else None
    return None


_PARAMS = ("pid", "project_id", "cid", "vid", "gid", "gen_id", "tcid", "rid", "rule_id", "oracle_rule_id", "ssid", "aid",
           "constraint_id")


async def project_access(request: Request, db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)) -> None:
    path = request.url.path
    if path.startswith(_GLOBAL_PREFIXES):
        return
    projects: set[int] = set()
    missing_project = False
    for name in _PARAMS:
        if name not in request.path_params:
            continue
        value = _parse_id(request.path_params[name])
        pid = _project_of(db, name, value, path)
        if pid is None:
            if name in ("pid", "project_id"):
                missing_project = True
            continue
        projects.add(pid)
    if request.method == "POST" and path.endswith(_BODY_PROJECT_PATHS):
        try:
            body = json.loads(await request.body() or b"{}")
        except ValueError:
            body = None
        pid = _parse_id(body.get("project_id") if isinstance(body, dict) else None)
        if db.get(models.Project, pid) is not None:
            projects.add(pid)
    if not projects:
        return  # nicht projektbezogen oder Objekt existiert nicht (404 kommt vom Endpunkt)
    if len(projects) > 1 or (missing_project and projects):
        # Unterobjekt gehoert zu einem anderen Projekt als im Pfad angegeben
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    pid = next(iter(projects))
    if not can_read(db, pid, user):
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    write = request.method not in SAFE_METHODS and not path.endswith(_READ_ONLY_POSTS)
    if write and not can_write(db, pid, user):
        raise HTTPException(status_code=403, detail="Keine Schreibfreigabe fuer dieses Projekt")
    if write and not _archive_exempt(request.method, path):
        project = db.get(models.Project, pid)
        if project is not None and project.archived_at is not None:
            raise HTTPException(status_code=409, detail="Das Projekt ist archiviert und schreibgeschuetzt")


MIGRATION_KEY = "project_memberships_v1"


def mark_migrated(db: Session) -> None:
    state = db.get(models.AppState, MIGRATION_KEY)
    if state is None:
        db.add(models.AppState(key=MIGRATION_KEY, value="1"))


def migrate_existing_projects(db: Session) -> None:
    """Einmalig beim Umstieg auf durchgesetzte Freigaben: alle vorhandenen Projekte allen bisherigen
    Nutzern freigeben (Editoren als editor, alle anderen als viewer), damit niemand etwas verliert."""
    if db.get(models.AppState, MIGRATION_KEY) is not None:
        return
    share_with_all_users(db, [p.id for p in db.query(models.Project).all()])
    mark_migrated(db)
    db.commit()


def is_example(db: Session, project_id: int) -> bool:
    project = db.get(models.Project, project_id)
    return bool(project is not None and project.is_example)


def ensure_example_admin(db: Session, project_id: int, user: User) -> None:
    """Beispielprojekte sind fuer alle freigegeben: Namen, Archiv und Freigaben verwaltet nur ein Admin."""
    if not is_admin(user) and is_example(db, project_id):
        raise HTTPException(status_code=403, detail="Beispielprojekte verwaltet nur ein Admin")


def hide_example_for(db: Session, project_id: int, user: User) -> bool:
    """Loeschen eines Beispielprojekts durch Nicht-Admins entfernt nur die eigene Freigabe.

    Das Beispiel bleibt fuer alle anderen erhalten. True, wenn so verfahren wurde.
    """
    if is_admin(user) or not is_example(db, project_id):
        return False
    m = membership(db, project_id, user)
    if m is not None:
        db.delete(m)
    db.flush()
    return True


def owner_membership(db: Session, project_id: int) -> Optional[ProjectMembership]:
    """Ersteller eines Projekts: die aelteste Freigabe mit Rolle "editor".

    Wer ein Projekt anlegt, erhaelt die erste Freigabe; verlaesst er das Projekt, rueckt der
    naechste Bearbeiter nach.
    """
    return db.query(ProjectMembership).filter(
        ProjectMembership.project_id == project_id, ProjectMembership.role == "editor"
    ).order_by(ProjectMembership.id).first()


def share_examples_with(db: Session, user: User) -> None:
    """Beispielprojekte einem (neuen) Nutzer freigeben."""
    if is_admin(user):
        return
    for p in db.query(models.Project).filter(models.Project.is_example.is_(True)).all():
        grant(db, p.id, user.id, default_role_for(user))
