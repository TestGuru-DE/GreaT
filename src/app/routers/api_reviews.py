"""Statischer Test (Reviews): Review-Listen und Schnellpruefung von Texten.

- GET    /api/reviews/lists?kind=&language=      Eintraege einer Liste (alle angemeldeten Nutzer)
- POST   /api/reviews/lists                      Eintrag anlegen (Schreibrecht)
- PUT    /api/reviews/lists/{entry_id}           Eintrag aendern (Schreibrecht)
- DELETE /api/reviews/lists/{entry_id}           Eintrag loeschen (Schreibrecht)
- POST   /api/reviews/lists/defaults             fehlende mitgelieferte Eintraege ergaenzen (Schreibrecht)
- POST   /api/reviews/scan                       Bad-Words in einem Text finden (ohne KI)

Reviews (zu pruefende Anforderungen; Lesen alle Angemeldeten, Aendern Admin/Editor):
- GET    /api/reviews/sessions                   alle Reviews
- POST   /api/reviews/sessions                   Review anlegen
- GET    /api/reviews/sessions/{review_id}       Review mit Anforderungen und Bad-Word-Fundstellen
- PUT    /api/reviews/sessions/{review_id}       Titel, Beschreibung, Sprache aendern
- DELETE /api/reviews/sessions/{review_id}       Review loeschen (Ersteller oder Admin)
- POST   /api/reviews/sessions/{review_id}/import/text|file   Anforderungen importieren
- PUT    /api/reviews/sessions/{review_id}/items/{item_id}    Anforderung aendern (Titel, Text, Kennung, Typ)
- DELETE /api/reviews/sessions/{review_id}/items/{item_id}    Anforderung entfernen
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth_deps import get_current_user, require_writer
from ..database import get_db
from ..models.auth import User
from ..ai import importer
from ..models.review import Review, ReviewItem, ReviewListEntry
from ..name_validation import reject_control_chars
from ..review import items as review_items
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


# ---------------------------------------------------------------------------
# Reviews: Sammlungen zu pruefender Anforderungen
# ---------------------------------------------------------------------------

MAX_ITEMS = 2000
MAX_ITEM_TEXT = 200_000


def _err(status: int, code: str, detail: str = "") -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "detail": detail})


def _clean(v: str) -> str:
    v = reject_control_chars(v.strip())
    if not v:
        raise ValueError("darf nicht leer sein")
    return v


class ReviewIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=5000)
    language: Language = "de"

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _clean(v)


class ReviewTextImportIn(BaseModel):
    title: str = Field(default="", max_length=300)
    text: str = Field(min_length=1, max_length=importer.MAX_TOTAL_CHARS)
    mode: Literal["auto", "whole", "paragraphs"] = "whole"


class ItemIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    key: Optional[str] = Field(default=None, max_length=100)
    text: str = Field(default="", max_length=MAX_ITEM_TEXT)
    item_type: Optional[Literal["requirement", "user_story"]] = None   # None = automatisch erkennen

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _clean(v)

    @field_validator("key")
    @classmethod
    def _key(cls, v: Optional[str]) -> Optional[str]:
        return (reject_control_chars(v.strip()) or None) if v is not None else None


def _iso(dt) -> Optional[str]:
    return dt.isoformat() if dt else None


def _get_review(db: Session, review_id: int) -> Review:
    r = db.get(Review, review_id)
    if r is None:
        raise _err(404, "review_not_found")
    return r


def _items(db: Session, review_id: int) -> List[ReviewItem]:
    return (db.query(ReviewItem).filter(ReviewItem.review_id == review_id)
            .order_by(ReviewItem.position, ReviewItem.id).all())


def _review_out(db: Session, r: Review, with_items: bool = False) -> dict:
    out = {"id": r.id, "title": r.title, "description": r.description, "language": r.language,
           "created_by_name": r.created_by_name, "created_at": _iso(r.created_at), "updated_at": _iso(r.updated_at),
           "item_count": db.query(func.count(ReviewItem.id)).filter(ReviewItem.review_id == r.id).scalar() or 0}
    if with_items:
        entries = db.query(ReviewListEntry).filter(ReviewListEntry.kind == "badword",
                                                   ReviewListEntry.language == r.language).all()
        out["items"] = [_item_out(x, entries) for x in _items(db, r.id)]
    return out


def _item_out(x: ReviewItem, entries) -> dict:
    hits = review_lists.find_badwords(x.text, entries)
    return {"id": x.id, "position": x.position, "key": x.key, "title": x.title, "text": x.text,
            "item_type": x.item_type, "type_auto": x.type_auto, "source_name": x.source_name,
            "source_kind": x.source_kind, "source_ref": x.source_ref,
            "hits": [{"start": h.start, "end": h.end, "text": h.text, "entry_id": h.entry_id,
                      "term": h.term, "hint": h.hint} for h in hits]}


def _touch(r: Review) -> None:
    r.updated_at = datetime.now(timezone.utc)


@router.get("/sessions")
def list_reviews(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list:
    return [_review_out(db, r) for r in db.query(Review).order_by(Review.updated_at.desc(), Review.id.desc())]


@router.post("/sessions", status_code=201)
def create_review(payload: ReviewIn, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> dict:
    r = Review(title=payload.title, description=payload.description, language=payload.language,
               created_by=user.id, created_by_name=user.username)
    db.add(r)
    db.commit()
    db.refresh(r)
    return _review_out(db, r, with_items=True)


@router.get("/sessions/{review_id}")
def get_review(review_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    return _review_out(db, _get_review(db, review_id), with_items=True)


@router.put("/sessions/{review_id}")
def update_review(review_id: int, payload: ReviewIn, db: Session = Depends(get_db),
                  _: User = Depends(require_writer)) -> dict:
    r = _get_review(db, review_id)
    r.title, r.description, r.language = payload.title, payload.description, payload.language
    _touch(r)
    db.commit()
    return _review_out(db, r, with_items=True)


@router.delete("/sessions/{review_id}", status_code=204)
def delete_review(review_id: int, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> None:
    r = _get_review(db, review_id)
    if user.role != "admin" and r.created_by != user.id:
        raise _err(403, "review_delete_forbidden")
    db.query(ReviewItem).filter(ReviewItem.review_id == r.id).delete(synchronize_session=False)
    db.delete(r)
    db.commit()


def _store(db: Session, r: Review, items: List[importer.Item], source_name: str, source_kind: str) -> int:
    """Importierte Anforderungen ans Ende anhaengen (flach); liefert die Zahl neuer Anforderungen."""
    flat = list(review_items.flatten(items))
    count = db.query(func.count(ReviewItem.id)).filter(ReviewItem.review_id == r.id).scalar() or 0
    if count + len(flat) > MAX_ITEMS:
        raise _err(422, "import_failed", f"too_many_items:{MAX_ITEMS}")
    if not flat:
        raise _err(422, "import_failed", "empty")
    for it, _path in flat:
        if len(it.text) > MAX_ITEM_TEXT:
            raise _err(422, "import_failed", f"too_much_text:{MAX_ITEM_TEXT}")
    for i, (it, path) in enumerate(flat):
        title = (path or it.title or it.text.strip().splitlines()[0])[:300]
        db.add(ReviewItem(review_id=r.id, position=count + i, key=(it.key or None) and it.key[:100], title=title,
                          text=it.text, item_type=review_items.detect_type(it.text, it.title or ""), type_auto=True,
                          source_name=source_name[:255], source_kind=source_kind,
                          source_ref=(it.source_ref or None) and it.source_ref[:200]))
    _touch(r)
    db.commit()
    return len(flat)


@router.post("/sessions/{review_id}/import/text")
def import_text(review_id: int, payload: ReviewTextImportIn, db: Session = Depends(get_db),
                _: User = Depends(require_writer)) -> dict:
    r = _get_review(db, review_id)
    try:
        items = importer.parse_text(payload.text, payload.title.strip(), payload.mode)
        importer.check_limits(items)
    except importer.ImportFailed as exc:
        raise _err(422, "import_failed", f"{exc.code}:{exc.detail}" if exc.detail else exc.code)
    added = _store(db, r, items, payload.title.strip() or "Text", "text")
    return {"added": added, "review": _review_out(db, r, with_items=True)}


@router.post("/sessions/{review_id}/import/file")
async def import_file(review_id: int, file: UploadFile = File(...),
                      mode: Literal["auto", "whole", "paragraphs"] = Form("auto"),
                      db: Session = Depends(get_db), _: User = Depends(require_writer)) -> dict:
    r = _get_review(db, review_id)
    name = (file.filename or "datei").replace("\\", "/").rsplit("/", 1)[-1][:255]
    data = await file.read(importer.MAX_FILE_BYTES + 1)
    try:
        if len(data) > importer.MAX_FILE_BYTES:
            raise importer.ImportFailed("file_too_large", str(importer.MAX_FILE_BYTES // (1024 * 1024)))
        items = importer.parse_file(name, data, mode)
        importer.check_limits(items)
        kind = importer.kind_of(name)
    except importer.ImportFailed as exc:
        raise _err(422, "import_failed", f"{exc.code}:{exc.detail}" if exc.detail else exc.code)
    added = _store(db, r, items, name, kind)
    return {"added": added, "review": _review_out(db, r, with_items=True)}


def _get_item(db: Session, review_id: int, item_id: int) -> ReviewItem:
    x = db.get(ReviewItem, item_id)
    if x is None or x.review_id != review_id:
        raise _err(404, "review_item_not_found")
    return x


@router.put("/sessions/{review_id}/items/{item_id}")
def update_item(review_id: int, item_id: int, payload: ItemIn, db: Session = Depends(get_db),
                _: User = Depends(require_writer)) -> dict:
    r = _get_review(db, review_id)
    x = _get_item(db, review_id, item_id)
    x.title, x.key, x.text = payload.title, payload.key, payload.text
    if payload.item_type is None:                       # automatisch (neu) erkennen
        x.item_type, x.type_auto = review_items.detect_type(x.text, x.title), True
    elif payload.item_type != x.item_type or not x.type_auto:
        x.item_type, x.type_auto = payload.item_type, False
    _touch(r)
    db.commit()
    return _review_out(db, r, with_items=True)


@router.delete("/sessions/{review_id}/items/{item_id}")
def delete_item(review_id: int, item_id: int, db: Session = Depends(get_db),
                _: User = Depends(require_writer)) -> dict:
    r = _get_review(db, review_id)
    x = _get_item(db, review_id, item_id)
    db.delete(x)
    for i, y in enumerate(i for i in _items(db, review_id) if i.id != x.id):
        y.position = i
    _touch(r)
    db.commit()
    return _review_out(db, r, with_items=True)
