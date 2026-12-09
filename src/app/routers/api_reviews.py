"""Statischer Test (Reviews): Review-Listen und Schnellpruefung von Texten.

- GET    /api/reviews/lists?kind=&language=      Eintraege einer Liste (alle angemeldeten Nutzer)
- POST   /api/reviews/lists                      Eintrag anlegen (Schreibrecht)
- PUT    /api/reviews/lists/{entry_id}           Eintrag aendern (Schreibrecht)
- DELETE /api/reviews/lists/{entry_id}           Eintrag loeschen (Schreibrecht)
- POST   /api/reviews/lists/defaults             fehlende mitgelieferte Eintraege ergaenzen (Schreibrecht)
- POST   /api/reviews/scan                       Bad-Words in einem Text finden (ohne KI)
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth_deps import get_current_user, require_writer
from ..database import get_db
from ..models.auth import User
from ..models.review import ReviewListEntry
from ..name_validation import reject_control_chars
from ..review import lists as review_lists

router = APIRouter(prefix="/api/reviews", tags=["reviews"])

Kind = Literal["badword", "check"]
Language = Literal["de", "en"]
MAX_SCAN_TEXT = 100_000


class EntryUpdate(BaseModel):
    term: str = Field(min_length=1, max_length=300)
    hint: str = Field(default="", max_length=2000)
    active: bool = True

    @field_validator("term")
    @classmethod
    def _term(cls, v: str) -> str:
        v = reject_control_chars(v.strip())
        if not v.rstrip("*").strip():
            raise ValueError("Der Begriff darf nicht leer sein")
        return v

    @field_validator("hint")
    @classmethod
    def _hint(cls, v: str) -> str:
        return v.strip()


class EntryIn(EntryUpdate):
    kind: Kind
    language: Language = "de"


class DefaultsIn(BaseModel):
    kind: Kind
    language: Language = "de"


class ScanIn(BaseModel):
    text: str = Field(default="", max_length=MAX_SCAN_TEXT)
    language: Language = "de"


def _out(e: ReviewListEntry) -> dict:
    return {"id": e.id, "kind": e.kind, "language": e.language, "term": e.term, "hint": e.hint,
            "active": e.active, "origin": e.origin, "position": e.position,
            "updated_at": e.updated_at, "updated_by_name": e.updated_by_name}


def _entry_or_404(db: Session, entry_id: int) -> ReviewListEntry:
    e = db.get(ReviewListEntry, entry_id)
    if e is None:
        raise HTTPException(status_code=404, detail="Listeneintrag nicht gefunden")
    return e


def _ensure_unique(db: Session, kind: str, language: str, term: str, exclude_id: int | None = None) -> None:
    q = db.query(ReviewListEntry.id).filter(ReviewListEntry.kind == kind, ReviewListEntry.language == language,
                                            func.lower(ReviewListEntry.term) == term.lower())
    if exclude_id is not None:
        q = q.filter(ReviewListEntry.id != exclude_id)
    if q.first():
        raise HTTPException(status_code=409, detail="Diesen Eintrag gibt es in der Liste schon")


@router.get("/lists")
def list_entries(kind: Kind, language: Language = "de", db: Session = Depends(get_db),
                 _: User = Depends(get_current_user)) -> List[dict]:
    rows = (db.query(ReviewListEntry)
            .filter(ReviewListEntry.kind == kind, ReviewListEntry.language == language)
            .order_by(ReviewListEntry.position, ReviewListEntry.id))
    return [_out(e) for e in rows]


@router.post("/lists", status_code=201)
def create_entry(payload: EntryIn, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> dict:
    _ensure_unique(db, payload.kind, payload.language, payload.term)
    last = (db.query(func.max(ReviewListEntry.position))
            .filter(ReviewListEntry.kind == payload.kind, ReviewListEntry.language == payload.language).scalar())
    e = ReviewListEntry(kind=payload.kind, language=payload.language, term=payload.term, hint=payload.hint,
                        active=payload.active, origin="user", position=(last if last is not None else -1) + 1,
                        updated_at=datetime.now(timezone.utc), updated_by_name=user.username)
    db.add(e)
    db.commit()
    return _out(e)


@router.put("/lists/{entry_id}")
def update_entry(entry_id: int, payload: EntryUpdate, db: Session = Depends(get_db),
                 user: User = Depends(require_writer)) -> dict:
    e = _entry_or_404(db, entry_id)
    _ensure_unique(db, e.kind, e.language, payload.term, exclude_id=e.id)
    e.term, e.hint, e.active = payload.term, payload.hint, payload.active
    e.updated_at, e.updated_by_name = datetime.now(timezone.utc), user.username
    db.commit()
    return _out(e)


@router.delete("/lists/{entry_id}", status_code=204)
def delete_entry(entry_id: int, db: Session = Depends(get_db), _: User = Depends(require_writer)) -> None:
    db.delete(_entry_or_404(db, entry_id))
    db.commit()


@router.post("/lists/defaults")
def restore_defaults(payload: DefaultsIn, db: Session = Depends(get_db), _: User = Depends(require_writer)) -> dict:
    added = review_lists.add_missing_defaults(db, payload.kind, payload.language)
    db.commit()
    return {"added": added}


@router.post("/scan")
def scan_text(payload: ScanIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    entries = db.query(ReviewListEntry).filter(ReviewListEntry.kind == "badword",
                                               ReviewListEntry.language == payload.language).all()
    hits = review_lists.find_badwords(payload.text, entries)
    return {"hits": [{"start": h.start, "end": h.end, "text": h.text, "entry_id": h.entry_id,
                      "term": h.term, "hint": h.hint} for h in hits]}
