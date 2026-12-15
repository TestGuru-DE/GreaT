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

KI-Review (Kette "review"; Starten und Pruefen Admin/Editor):
- POST   /api/reviews/sessions/{review_id}/runs                 KI-Review starten (je Anforderung ein Lauf)
- GET    /api/reviews/sessions/{review_id}/runs                 Laeufe des Reviews
- GET    /api/reviews/sessions/{review_id}/runs/{run_id}        Lauf mit Dialog, Bewertung und Befunden
- DELETE /api/reviews/sessions/{review_id}/runs/{run_id}        Lauf loeschen
- PUT    /api/reviews/sessions/{review_id}/findings/{finding_id}          Befund annehmen/ablehnen
- POST   /api/reviews/sessions/{review_id}/runs/{run_id}/findings/review  mehrere Befunde auf einmal pruefen
- POST   /api/reviews/sessions/{review_id}/runs/{run_id}/list-suggestions/{index}  Listen-Vorschlag uebernehmen/verwerfen
- GET    /api/reviews/sessions/{review_id}/report?format=md|csv   Bericht (angenommene Befunde, Bewertung)
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..api_token_guard import reject_api_tokens
from ..auth_deps import get_current_user, require_writer
from ..database import get_db
from ..models.auth import User
from ..ai import importer
from ..ai import chain as ai_chain
from ..models.review import Review, ReviewFinding, ReviewItem, ReviewListEntry, ReviewRun
from ..name_validation import reject_control_chars
from ..review import items as review_items
from ..review import criteria as review_criteria
from ..review import lists as review_lists
from ..review import report as review_report
from ..review import run as review_run
from ..export_utils import content_disposition
from .api_ai_analysis import _usable_provider

# Nur in der Oberflaeche: vertrauliche Anforderungstexte sind fuer API-Tokens gesperrt
router = APIRouter(prefix="/api/reviews", tags=["reviews"], dependencies=[Depends(reject_api_tokens)])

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
        last = _last_runs(db, r.id)
        out["items"] = [_item_out(x, entries, last.get(x.id)) for x in _items(db, r.id)]
        out["running"] = _busy(db, r.id)
    return out


def _last_runs(db: Session, review_id: int) -> dict:
    """Juengster Lauf je Anforderung (Kurzform)."""
    out: dict = {}
    for run in db.query(ReviewRun).filter(ReviewRun.review_id == review_id).order_by(ReviewRun.id.desc()):
        if run.item_id is not None and run.item_id not in out:
            out[run.item_id] = _run_summary(db, run)
    return out


def _item_out(x: ReviewItem, entries, last_run: Optional[dict] = None) -> dict:
    hits = review_lists.find_badwords(x.text, entries)
    return {"last_run": last_run, "id": x.id, "position": x.position, "key": x.key, "title": x.title, "text": x.text,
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
                  user: User = Depends(require_writer)) -> dict:
    r = _get_review(db, review_id)
    # Titel, Beschreibung und Sprache aendern nur Ersteller oder Admin (wie beim Loeschen)
    if user.role != "admin" and r.created_by != user.id:
        raise _err(403, "review_change_forbidden")
    r.title, r.description, r.language = payload.title, payload.description, payload.language
    _touch(r)
    db.commit()
    return _review_out(db, r, with_items=True)


@router.delete("/sessions/{review_id}", status_code=204)
def delete_review(review_id: int, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> None:
    r = _get_review(db, review_id)
    if user.role != "admin" and r.created_by != user.id:
        raise _err(403, "review_delete_forbidden")
    _ensure_idle(db, r.id)
    _delete_runs(db, db.query(ReviewRun.id).filter(ReviewRun.review_id == r.id))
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
        raise _err(422, "import_failed", f"{exc.code}:{exc.detail}" if exc.detail else exc.code) from exc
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
        raise _err(422, "import_failed", f"{exc.code}:{exc.detail}" if exc.detail else exc.code) from exc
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
    _ensure_idle(db, review_id)
    _delete_runs(db, db.query(ReviewRun.id).filter(ReviewRun.item_id == x.id))
    db.delete(x)
    for i, y in enumerate(i for i in _items(db, review_id) if i.id != x.id):
        y.position = i
    _touch(r)
    db.commit()
    return _review_out(db, r, with_items=True)


# ---------------------------------------------------------------------------
# KI-Review
# ---------------------------------------------------------------------------

MAX_RUN_ITEMS = 200
MAX_RUN_TEXT = 100_000


class ReviewRunIn(BaseModel):
    item_ids: List[int] = Field(default_factory=list, max_length=MAX_ITEMS)   # leer = alle Anforderungen
    provider_id: int
    privacy_ack: bool = False


class FindingIn(BaseModel):
    status: Optional[Literal["open", "accepted", "rejected"]] = None
    reject_reason: Optional[Literal["", "wrong", "duplicate", "irrelevant", "no_source"]] = None
    reject_note: Optional[str] = Field(default=None, max_length=500)

    @field_validator("reject_note")
    @classmethod
    def _note(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else reject_control_chars(v).strip()


class FindingsReviewIn(BaseModel):
    status: Literal["open", "accepted", "rejected"]
    ids: Optional[List[int]] = Field(default=None, max_length=1000)
    only_open: bool = False
    only_quoted: bool = False


def _busy(db: Session, review_id: int) -> bool:
    runs = (db.query(ReviewRun).filter(ReviewRun.review_id == review_id,
                                       ReviewRun.status.in_(("queued", "running"))).all())
    for run in runs:
        review_run.mark_interrupted(db, run)
    return any(review_run.is_active(run.id) for run in runs)


def _ensure_idle(db: Session, review_id: int) -> None:
    if _busy(db, review_id):
        raise _err(409, "run_already_running")


def _delete_runs(db: Session, ids_query) -> None:
    ids = [i for (i,) in ids_query]
    if ids:
        db.query(ReviewFinding).filter(ReviewFinding.run_id.in_(ids)).delete(synchronize_session=False)
        db.query(ReviewRun).filter(ReviewRun.id.in_(ids)).delete(synchronize_session=False)


def _ratings(run: ReviewRun) -> dict:
    return json.loads(run.ratings_json or "{}")


def _run_summary(db: Session, run: ReviewRun) -> dict:
    review_run.mark_interrupted(db, run)
    counts = dict(db.query(ReviewFinding.status, func.count(ReviewFinding.id))
                  .filter(ReviewFinding.run_id == run.id).group_by(ReviewFinding.status).all())
    ratings = _ratings(run)
    return {"id": run.id, "item_id": run.item_id, "item_title": run.item_title, "item_type": run.item_type,
            "provider_name": run.provider_name, "model": run.model, "language": run.language,
            "status": run.status, "error_code": run.error_code, "failed_step": run.failed_step,
            "step_count": run.step_count, "steps_done": len(json.loads(run.steps_json or "[]")),
            "total_tokens": run.total_tokens, "created_by_name": run.created_by_name,
            "created_at": _iso(run.created_at), "started_at": _iso(run.started_at),
            "finished_at": _iso(run.finished_at), "step_started_at": _iso(run.step_started_at),
            "chain_version": run.chain_version,
            "finding_count": sum(counts.values()), "open_count": counts.get("open", 0),
            "accepted_count": counts.get("accepted", 0), "rejected_count": counts.get("rejected", 0),
            "rating_avg": round(sum(ratings.values()) / len(ratings), 1) if ratings else None}


def _finding_out(f: ReviewFinding) -> dict:
    return {"id": f.id, "position": f.position, "criterion": f.criterion, "severity": f.severity,
            "issue": f.issue, "suggestion": f.suggestion, "source_quote": f.source_quote,
            "quote_start": f.quote_start, "quote_end": f.quote_end, "status": f.status,
            "reviewed_by_name": f.reviewed_by_name, "reviewed_at": _iso(f.reviewed_at),
            "reject_reason": f.reject_reason, "reject_note": f.reject_note}


_SEVERITY_ORDER = {s: i for i, s in enumerate(review_criteria.SEVERITIES)}


def _run_full(db: Session, run: ReviewRun) -> dict:
    out = _run_summary(db, run)
    findings = db.query(ReviewFinding).filter(ReviewFinding.run_id == run.id).all()
    findings.sort(key=lambda f: (_SEVERITY_ORDER.get(f.severity, 9), f.position, f.id))
    chain_changed = None
    if run.chain_version:
        steps, is_default = ai_chain.load_chain(db, "review")
        chain_changed = ai_chain.fingerprint(db, steps, is_default, run.language, run.provider_id) != run.chain_version
    out.update({"input_text": run.input_text, "steps": json.loads(run.steps_json or "[]"),
                "criteria": review_criteria.criteria_for(run.item_type), "ratings": _ratings(run),
                "summary": run.summary, "list_suggestions": _list_suggestions_out(db, run),
                "findings": [_finding_out(f) for f in findings], "chain_changed": chain_changed})
    return out


def _get_run(db: Session, review_id: int, run_id: int) -> ReviewRun:
    run = db.get(ReviewRun, run_id)
    if run is None or run.review_id != review_id:
        raise _err(404, "run_not_found")
    return run


@router.post("/sessions/{review_id}/runs", status_code=202)
def start_runs(review_id: int, payload: ReviewRunIn, db: Session = Depends(get_db),
               user: User = Depends(require_writer)) -> dict:
    """KI-Review starten: je Anforderung ein Lauf, die Laeufe werden nacheinander abgearbeitet."""
    r = _get_review(db, review_id)
    all_items = _items(db, review_id)
    if payload.item_ids:
        wanted = list(dict.fromkeys(payload.item_ids))
        by_id = {x.id: x for x in all_items}
        missing = [i for i in wanted if i not in by_id]
        if missing:
            raise _err(404, "review_item_not_found")
        chosen = [by_id[i] for i in wanted]
    else:
        chosen = all_items
    chosen = [x for x in chosen if x.text.strip()]
    if not chosen:
        raise _err(422, "requirement_empty")
    if len(chosen) > MAX_RUN_ITEMS:
        raise _err(422, "review_too_many_items", str(MAX_RUN_ITEMS))
    if any(len(x.text) > MAX_RUN_TEXT for x in chosen):
        raise _err(422, "requirement_too_long", str(MAX_RUN_TEXT))
    provider = _usable_provider(db, user, payload.provider_id, payload.privacy_ack)
    _ensure_idle(db, review_id)
    steps, is_default = ai_chain.load_chain(db, "review")
    version = ai_chain.fingerprint(db, steps, is_default, r.language, provider.id)
    runs = []
    for x in chosen:
        title = f"{x.key} {x.title}".strip() if x.key else x.title
        run = ReviewRun(review_id=r.id, item_id=x.id, item_title=title[:300], item_type=x.item_type,
                        input_text=x.text, provider_id=provider.id, provider_name=provider.name,
                        model=provider.model, language=r.language, status="queued", step_count=len(steps),
                        chain_version=version, created_by=user.id, created_by_name=user.username)
        db.add(run)
        runs.append(run)
    _touch(r)
    db.commit()
    review_run.start([run.id for run in runs], user.id)
    for run in runs:
        db.refresh(run)
    return {"runs": [_run_summary(db, run) for run in runs]}


@router.get("/sessions/{review_id}/runs")
def list_runs(review_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list:
    _get_review(db, review_id)
    runs = db.query(ReviewRun).filter(ReviewRun.review_id == review_id).order_by(ReviewRun.id.desc()).all()
    return [_run_summary(db, run) for run in runs]


@router.get("/sessions/{review_id}/runs/{run_id}")
def get_run(review_id: int, run_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    return _run_full(db, _get_run(db, review_id, run_id))


@router.delete("/sessions/{review_id}/runs/{run_id}", status_code=204)
def delete_run(review_id: int, run_id: int, db: Session = Depends(get_db), _: User = Depends(require_writer)) -> None:
    run = _get_run(db, review_id, run_id)
    review_run.mark_interrupted(db, run)
    if run.status in ("queued", "running"):
        raise _err(409, "run_already_running")
    _delete_runs(db, [(run.id,)])
    db.commit()


def _set_status(f: ReviewFinding, status: str, reviewer: str) -> None:
    """Status mit Pruefnachweis setzen; "open" loescht Nachweis und Ablehnungsgrund."""
    if f.status == status:
        return
    f.status = status
    if status == "open":
        f.reviewed_by_name = f.reviewed_at = None
    else:
        f.reviewed_by_name, f.reviewed_at = reviewer, datetime.now(timezone.utc).replace(tzinfo=None)
    if status != "rejected":
        f.reject_reason = f.reject_note = None


@router.put("/sessions/{review_id}/findings/{finding_id}")
def update_finding(review_id: int, finding_id: int, payload: FindingIn, db: Session = Depends(get_db),
                   user: User = Depends(require_writer)) -> dict:
    f = db.get(ReviewFinding, finding_id)
    run = db.get(ReviewRun, f.run_id) if f else None
    if f is None or run is None or run.review_id != review_id:
        raise _err(404, "finding_not_found")
    if payload.status is not None:
        _set_status(f, payload.status, user.username)
    if f.status == "rejected":
        if payload.reject_reason is not None:
            f.reject_reason = payload.reject_reason or None
        if payload.reject_note is not None:
            f.reject_note = payload.reject_note or None
    db.commit()
    return _run_full(db, run)


@router.post("/sessions/{review_id}/runs/{run_id}/findings/review")
def review_findings(review_id: int, run_id: int, payload: FindingsReviewIn, db: Session = Depends(get_db),
                    user: User = Depends(require_writer)) -> dict:
    """Mehrere Befunde eines Laufs auf einmal pruefen (z. B. "Alle annehmen")."""
    run = _get_run(db, review_id, run_id)
    q = db.query(ReviewFinding).filter(ReviewFinding.run_id == run.id)
    if payload.ids is not None:
        q = q.filter(ReviewFinding.id.in_(payload.ids))
    for f in q.all():
        if payload.only_open and f.status != "open":
            continue
        if payload.status == "accepted" and payload.only_quoted and f.quote_start is None:
            continue
        _set_status(f, payload.status, user.username)
    db.commit()
    return _run_full(db, run)


# ---------------------------------------------------------------------------
# Listen-Vorschlaege der KI und Bericht
# ---------------------------------------------------------------------------

class ListSuggestionIn(BaseModel):
    action: Literal["adopt", "dismiss", "reopen"]
    term: Optional[str] = Field(default=None, min_length=1, max_length=300)   # vor dem Uebernehmen anpassen
    hint: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("term", "hint")
    @classmethod
    def _text(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else reject_control_chars(v.strip())


def _in_list(db: Session, kind: str, language: str, term: str) -> Optional[ReviewListEntry]:
    return (db.query(ReviewListEntry).filter(ReviewListEntry.kind == kind, ReviewListEntry.language == language,
                                             func.lower(ReviewListEntry.term) == term.lower()).first())


def _list_suggestions_out(db: Session, run: ReviewRun) -> list:
    """Vorschlaege mit Status: open, adopted, dismissed; in_list = Begriff steht schon in der Liste."""
    out = []
    for i, x in enumerate(json.loads(run.list_suggestions_json or "[]")):
        entry = _in_list(db, x.get("list", ""), run.language, x.get("term", ""))
        out.append({"index": i, "list": x.get("list"), "term": x.get("term"), "hint": x.get("hint", ""),
                    "status": x.get("status", "open"), "in_list": entry is not None,
                    "decided_by_name": x.get("decided_by_name")})
    return out


@router.post("/sessions/{review_id}/runs/{run_id}/list-suggestions/{index}")
def decide_list_suggestion(review_id: int, run_id: int, index: int, payload: ListSuggestionIn,
                           db: Session = Depends(get_db), user: User = Depends(require_writer)) -> dict:
    """KI-Vorschlag fuer Bad-Word-Liste oder Checkliste uebernehmen (Herkunft "ai") oder verwerfen."""
    run = _get_run(db, review_id, run_id)
    items = json.loads(run.list_suggestions_json or "[]")
    if not 0 <= index < len(items):
        raise _err(404, "list_suggestion_not_found")
    x = items[index]
    if payload.action == "adopt":
        term = payload.term or x.get("term", "")
        hint = payload.hint if payload.hint is not None else x.get("hint", "")
        if not term.rstrip("*").strip():
            raise _err(422, "list_suggestion_empty")
        if _in_list(db, x["list"], run.language, term) is not None:
            raise _err(409, "review_entry_exists")
        last = (db.query(func.max(ReviewListEntry.position))
                .filter(ReviewListEntry.kind == x["list"], ReviewListEntry.language == run.language).scalar())
        db.add(ReviewListEntry(kind=x["list"], language=run.language, term=term, hint=hint, active=True, origin="ai",
                               position=(last if last is not None else -1) + 1,
                               updated_at=datetime.now(timezone.utc), updated_by_name=user.username))
        x.update({"term": term, "hint": hint, "status": "adopted"})
    elif payload.action == "dismiss":
        x["status"] = "dismissed"
    else:
        if x.get("status") == "adopted":                 # uebernommene Eintraege pflegt man in der Liste
            raise _err(409, "list_suggestion_adopted")
        x["status"] = "open"
    x["decided_by_name"] = None if x["status"] == "open" else user.username
    run.list_suggestions_json = json.dumps(items, ensure_ascii=False)
    db.commit()
    return _run_full(db, run)


def _report_name(review: Review, ext: str) -> str:
    base = "".join(c if c.isalnum() or c in "-_" else "-" for c in review.title).strip("-")[:60] or "review"
    return f"review-{base}.{ext}"


@router.get("/sessions/{review_id}/report")
def get_report(review_id: int, format: Literal["md", "csv"] = Query("md"), db: Session = Depends(get_db),
               _: User = Depends(get_current_user)) -> Response:
    """Bericht: je Anforderung Bewertung und angenommene Befunde des juengsten abgeschlossenen KI-Reviews."""
    r = _get_review(db, review_id)
    if format == "csv":
        return Response(content=review_report.csv_text(db, r), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": content_disposition(_report_name(r, "csv"))})
    return Response(content=review_report.markdown(db, r).encode("utf-8"), media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": content_disposition(_report_name(r, "md"))})
