"""Health-Check Endpoint – REQ-4008.

Ohne Anmeldung nur der Zustand ("ok"/"degraded"), damit Startskripte und Monitoring pruefen koennen,
ob der Server antwortet. Version, Laufzeit und Datenbankzustand nur fuer angemeldete Admins.
"""
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..auth_deps import _validate_token_and_load_user
from ..database import get_db
from ..logging_config import get_logger
from ..version import __version__

router = APIRouter(tags=["health"])
log = get_logger(__name__)
_start_time = time.time()


def _ping(db: Session) -> None:
    db.execute(text("SELECT 1"))


@router.get("/health")
def health_check(request: Request, db: Session = Depends(get_db)):
    """Systemstatus pruefen: Status; fuer Admins zusaetzlich Version, DB-Erreichbarkeit, Uptime."""
    db_status = "ok"
    try:
        _ping(db)
    except Exception as exc:  # noqa: BLE001 – Zustand melden, Ursache nur ins Log
        log.warning("health_db_error", error=type(exc).__name__)
        db_status = "error"
    status = "ok" if db_status == "ok" else "degraded"

    user, _ = _validate_token_and_load_user(request.cookies.get("access_token"), db)
    if not (user and user.role == "admin"):
        return {"status": status}
    return {
        "status": status,
        "version": __version__,
        "db": db_status,
        "uptime_seconds": int(time.time() - _start_time),
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
