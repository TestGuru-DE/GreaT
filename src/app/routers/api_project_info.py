"""Projektinformationen und Dateianhaenge eines Projekts.

Endpoints:
- GET    /api/projects/{pid}/info                  - Informationen und Anhangliste
- PUT    /api/projects/{pid}/info                  - Informationen speichern (komplett)
- POST   /api/projects/{pid}/attachments           - Datei anhaengen (multipart, Limit je Datei)
- GET    /api/projects/{pid}/attachments/{aid}     - Datei herunterladen
- DELETE /api/projects/{pid}/attachments/{aid}     - Anhang loeschen
"""
from __future__ import annotations

from datetime import datetime
from typing import List
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from .. import models
from ..api_types import DbId
from ..auth_deps import require_api_capable, require_writer
from ..database import get_db
from ..project_info import (
    MAX_ATTACHMENTS_PER_PROJECT,
    ProjectInfo,
    clean_filename,
    dump_info,
    load_info,
    max_attachment_bytes,
    safe_content_type,
)

router = APIRouter(tags=["Projektinformationen"], dependencies=[Depends(require_api_capable)])


class AttachmentRead(BaseModel):
    id: int
    filename: str
    content_type: str
    size: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectInfoResponse(BaseModel):
    info: ProjectInfo
    attachments: List[AttachmentRead]
    max_attachment_bytes: int


def _project(db: Session, pid: int) -> models.Project:
    project = db.get(models.Project, pid)
    if project is None:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    return project


def _response(project: models.Project) -> ProjectInfoResponse:
    return ProjectInfoResponse(
        info=load_info(project.info_json),
        attachments=[AttachmentRead.model_validate(a) for a in project.attachments],
        max_attachment_bytes=max_attachment_bytes(),
    )


@router.get("/projects/{pid}/info", response_model=ProjectInfoResponse, response_model_by_alias=False)
def get_project_info(pid: DbId, db: Session = Depends(get_db)):
    return _response(_project(db, pid))


@router.put("/projects/{pid}/info", response_model=ProjectInfoResponse, response_model_by_alias=False)
def update_project_info(
    pid: DbId,
    payload: ProjectInfo,
    db: Session = Depends(get_db),
    current_user=Depends(require_writer),
):
    project = _project(db, pid)
    project.info_json = dump_info(payload)
    project.last_modified_by = current_user.id
    project.last_modified_at = datetime.now()
    db.commit()
    db.refresh(project)
    return _response(project)


@router.post("/projects/{pid}/attachments", response_model=AttachmentRead, status_code=201)
async def upload_attachment(
    pid: DbId,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_writer),
):
    project = _project(db, pid)
    if len(project.attachments) >= MAX_ATTACHMENTS_PER_PROJECT:
        raise HTTPException(status_code=409, detail="Die Hoechstzahl an Anhaengen fuer dieses Projekt ist erreicht")
    limit = max_attachment_bytes()
    if file.size is not None and file.size > limit:
        raise HTTPException(status_code=413, detail="Die Datei ueberschreitet die zulaessige Groesse je Anhang")
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(status_code=413, detail="Die Datei ueberschreitet die zulaessige Groesse je Anhang")
    if not data:
        raise HTTPException(status_code=400, detail="Die Datei ist leer")
    attachment = models.ProjectAttachment(
        project_id=project.id,
        filename=clean_filename(file.filename),
        content_type=safe_content_type(file.content_type),
        size=len(data),
        data=data,
        created_by=current_user.id,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


def _attachment(db: Session, pid: int, aid: int) -> models.ProjectAttachment:
    attachment = db.get(models.ProjectAttachment, aid)
    if attachment is None or attachment.project_id != pid:
        raise HTTPException(status_code=404, detail="Anhang nicht gefunden")
    return attachment


@router.get("/projects/{pid}/attachments/{aid}")
def download_attachment(pid: DbId, aid: DbId, db: Session = Depends(get_db)):
    attachment = _attachment(db, pid, aid)
    ascii_name = attachment.filename.encode("ascii", "replace").decode().replace('"', "_").replace("?", "_")
    return Response(
        content=attachment.data,
        media_type=safe_content_type(attachment.content_type),
        headers={
            # Immer als Download, nie im Browser ausfuehren
            "Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(attachment.filename)}",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )


@router.delete("/projects/{pid}/attachments/{aid}", dependencies=[Depends(require_writer)])
def delete_attachment(pid: DbId, aid: DbId, db: Session = Depends(get_db)):
    attachment = _attachment(db, pid, aid)
    db.delete(attachment)
    db.commit()
    return {"ok": True, "id": aid}
