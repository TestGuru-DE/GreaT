"""Updater-API (nur Admins, nicht per API-Token).

- GET  /api/updates            Einstellungen, Status, Installationsart, bereitgelegtes Update
- PUT  /api/updates/settings   Modus (off/check/auto), beim Start pruefen, Vorabversionen
- POST /api/updates/check      Jetzt pruefen
- POST /api/updates/prepare    Herunterladen, Signatur pruefen, optional Sicherung, bereitlegen
- POST /api/updates/restart    Server beenden, damit Start.bat/start.sh das Update einspielt
"""
from __future__ import annotations

import os
import threading

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth_deps import require_admin
from ..database import get_db
from ..models.auth import User
from ..updater import core
from ..version import __version__

router = APIRouter(prefix="/api/updates", tags=["updates"])

RESTART_EXIT_CODE = 75


class UpdateSettingsRequest(BaseModel):
    mode: str
    check_on_start: bool = True
    allow_prerelease: bool = False


class PrepareRequest(BaseModel):
    backup: bool = True


def _overview(db: Session) -> dict:
    return {
        "current_version": __version__,
        "settings": core.get_settings(db),
        "status": core.get_status(db),
        "install_kind": core.install_kind(),
        "public_key_present": core.public_key_bytes() is not None,
        "pending": core.pending_update(),
        "last_result": core.last_update_result(),
        "restart_supported": os.getenv("GREAT_RESTART_SUPPORTED") == "1",
    }


@router.get("")
def get_updates(db: Session = Depends(get_db), current_user: User = Depends(require_admin)) -> dict:
    return _overview(db)


@router.put("/settings")
def put_update_settings(payload: UpdateSettingsRequest, db: Session = Depends(get_db),
                        current_user: User = Depends(require_admin)) -> dict:
    try:
        core.save_settings(db, payload.mode, payload.check_on_start, payload.allow_prerelease)
    except ValueError:
        raise HTTPException(status_code=422, detail={"code": "invalid_update_mode",
                                                     "detail": "Unbekannter Update-Modus"}) from None
    return _overview(db)


@router.post("/check")
def post_check(db: Session = Depends(get_db), current_user: User = Depends(require_admin)) -> dict:
    core.check_for_update(db)
    return _overview(db)


@router.post("/prepare")
def post_prepare(payload: PrepareRequest, db: Session = Depends(get_db),
                 current_user: User = Depends(require_admin)) -> dict:
    try:
        core.prepare_update(db, backup=payload.backup)
    except core.UpdateError as exc:
        raise HTTPException(status_code=409, detail={"code": f"update_{exc.args[0]}",
                                                     "detail": "Das Update kann nicht vorbereitet werden"}) from exc
    return _overview(db)


@router.post("/restart")
def post_restart(current_user: User = Depends(require_admin)) -> dict:
    """Beendet den Server mit Code 75; das Startskript spielt das Update ein und startet neu."""
    if os.getenv("GREAT_RESTART_SUPPORTED") != "1":
        raise HTTPException(status_code=409, detail={
            "code": "restart_not_supported",
            "detail": "Neustart nur moeglich, wenn G.R.E.A.T. mit Start.bat oder start.sh gestartet wurde"})
    threading.Timer(1.0, lambda: os._exit(RESTART_EXIT_CODE)).start()
    return {"restarting": True}
