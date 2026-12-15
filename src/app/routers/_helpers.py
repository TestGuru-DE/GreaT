"""Gemeinsame Helfer der Router fuer Anforderungs-Analyse, Reviews und Story-Splitting."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException


def err(status: int, code: str, detail: str = "") -> HTTPException:
    """Fehler mit sprachneutralem Code (die Oberflaeche uebersetzt ihn)."""
    return HTTPException(status_code=status, detail={"code": code, "detail": detail})


def iso(dt) -> Optional[str]:
    """Zeitpunkt als ISO-Text mit Zeitzone.

    Die DateTime-Spalten speichern UTC ohne Zeitzone; naive Werte gelten deshalb als UTC.
    Nicht-datetime-Werte (z. B. bereits Text) bleiben unveraendert, leere Werte werden None.
    """
    if not dt:
        return None
    if not isinstance(dt, datetime):
        return dt
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def set_review_status(obj, status: str, reviewer: str) -> None:
    """Status mit Pruefnachweis setzen; "open" loescht Nachweis und Ablehnungsgrund.

    obj braucht die Felder status, reviewed_by_name, reviewed_at, reject_reason, reject_note.
    """
    if obj.status == status:
        return
    obj.status = status
    if status == "open":
        obj.reviewed_by_name = obj.reviewed_at = None
    else:
        obj.reviewed_by_name, obj.reviewed_at = reviewer, datetime.now(timezone.utc)
    if status != "rejected":
        obj.reject_reason = obj.reject_note = None
