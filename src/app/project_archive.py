"""Projekte archivieren: Archivstatus in der App und vollstaendige Archivdatei je Projekt.

Die Archivdatei ist eine Sicherung im bekannten Format (backup.json + attachments/) mit genau
einem Projekt und dem Kennzeichen "kind": "project-archive". Sie enthaelt alles, was zum Projekt
gehoert (Kategorien und Werte, Regeln, Constraints, Entscheidungstabelle, Seed-Saetze,
Generierungen mit Testfaellen, Projektinformationen und Anhaenge), aber keine
projektuebergreifenden Datenklassen, keine Benutzer und keine Freigaben.
"""
from __future__ import annotations

import io
import json
import re
import zipfile
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from . import models
from .name_validation import reject_control_chars

ARCHIVE_KIND = "project-archive"
ARCHIVE_SUFFIX = ".great-archiv.zip"
RESTORED_SUFFIX = "wiederhergestellt"


def archive_filename(project_name: str) -> str:
    """Dateiname ohne Pfad- und Steuerzeichen."""
    safe = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", project_name).strip(" .") or "projekt"
    return f"{safe[:150]}{ARCHIVE_SUFFIX}"


def build_project_archive(db: Session, project: models.Project) -> bytes:
    """Archivdatei (ZIP-Bytes) fuer ein Projekt."""
    from .routers.api_backup import _export_data

    blobs: dict[str, bytes] = {}
    data = _export_data(db, blobs, project_ids=[project.id], include_global=False)
    data["kind"] = ARCHIVE_KIND
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("backup.json", json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
        for path, content in blobs.items():
            zf.writestr(path, content)
    return buffer.getvalue()


def _free_name(db: Session, name: str) -> str:
    """Freier Projektname: bei Konflikt "Name (wiederhergestellt)", dann "(wiederhergestellt 2)" ..."""
    from .name_validation import find_project_by_name

    if find_project_by_name(db, name) is None:
        return name
    for n in range(1, 101):
        suffix = f" ({RESTORED_SUFFIX})" if n == 1 else f" ({RESTORED_SUFFIX} {n})"
        candidate = name[: 200 - len(suffix)] + suffix
        if find_project_by_name(db, candidate) is None:
            return candidate
    raise HTTPException(status_code=409, detail="Ein Projekt mit diesem Namen existiert bereits")


def import_project_archive(db: Session, content: bytes, max_bytes: int) -> tuple[models.Project, bool]:
    """Archivdatei einlesen und das Projekt als aktives Projekt anlegen (ohne Commit).

    Gibt (Projekt, umbenannt) zurueck.
    """
    from .routers.api_backup import _restore_data, load_backup_zip

    backup, blobs = load_backup_zip(content, None, max_bytes)
    if len(backup.projects) != 1:
        raise HTTPException(status_code=400, detail="Die Datei ist kein Projektarchiv")
    proj = backup.projects[0]
    # Projektuebergreifende Daten nie aus einem Projektarchiv uebernehmen
    proj.dataclasses = []
    proj.data_nodes = []
    original = (proj.name or "").strip()
    try:
        reject_control_chars(original)
    except ValueError:
        original = ""
    if not original or len(original) > 200:
        raise HTTPException(status_code=400, detail="Die Datei ist kein Projektarchiv")
    proj.name = _free_name(db, original)
    created: list[models.Project] = []
    _restore_data(db, backup, blobs, keep_archived=False, created=created)
    return created[0], proj.name != original


def set_archived(project: models.Project, archived: bool) -> None:
    project.archived_at = datetime.now(timezone.utc) if archived else None
