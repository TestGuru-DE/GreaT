"""Story-Splitting: grosse User Stories mit KI-Hilfe in kleinere zerlegen (Bereich Reviews).

Lesen duerfen alle Angemeldeten; Anlegen, Aendern, Loeschen und Starten Admin/Editor.

Zerlegungen:
- GET    /api/reviews/splits                       Liste mit Stand des juengsten Laufs
- POST   /api/reviews/splits                       anlegen aus Text, Anforderung eines Reviews
                                                     (``review_item_id``) oder der Analyse (``requirement_id``)
- GET    /api/reviews/splits/{split_id}            Zerlegung mit ihren Laeufen
- PUT    /api/reviews/splits/{split_id}            Titel, Text, Sprache, vorgegebene Muster aendern
- DELETE /api/reviews/splits/{split_id}            loeschen (mit Laeufen)

Laeufe (Kette "split"):
- POST   /api/reviews/splits/{split_id}/runs               Lauf starten (im Hintergrund)
- GET    /api/reviews/splits/{split_id}/runs/{run_id}      Ergebnis: INVEST vorher, Empfehlung, Teil-Stories
- DELETE /api/reviews/splits/{split_id}/runs/{run_id}      Lauf loeschen
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from ..ai import chain as ai_chain
from ..auth_deps import get_current_user, require_writer
from ..database import get_db
from ..models.ai import AiAnalysis, AiRequirement
from ..models.auth import User
from ..models.review import Review, ReviewItem, StorySplit, StorySplitNode, StorySplitRun
from ..name_validation import reject_control_chars
from ..review import split_run, splitting
from .api_ai_analysis import _usable_provider

router = APIRouter(prefix="/api/reviews", tags=["reviews"])

MAX_TEXT = 20_000
TITLE_MAX = 300


def _err(status: int, code: str, detail: str = "") -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "detail": detail})


def _iso(dt) -> Optional[str]:
    return dt.isoformat() if dt else None


def _patterns(values: List[str]) -> List[str]:
    unknown = [v for v in values if str(v).strip().lower() not in splitting.PATTERNS]
    if unknown:
        raise _err(422, "split_pattern_unknown", ", ".join(unknown)[:200])
    return splitting.clean_patterns(values)


def _title(v: str) -> str:
    v = " ".join(v.split())[:TITLE_MAX]
    if v:
        reject_control_chars(v)
    return v


def _auto_title(text: str) -> str:
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    return first[:80] + ("…" if len(first) > 80 else "")


class SplitIn(BaseModel):
    title: str = Field(default="", max_length=TITLE_MAX)
    text: str = Field(default="", max_length=MAX_TEXT)
    language: Optional[Literal["de", "en"]] = None
    patterns: List[str] = Field(default_factory=list, max_length=len(splitting.PATTERNS))
    review_item_id: Optional[int] = None          # Anforderung eines Reviews
    requirement_id: Optional[int] = None          # Anforderung der Analyse

    @field_validator("title")
    @classmethod
    def _t(cls, v: str) -> str:
        return _title(v)


class SplitUpdateIn(BaseModel):
    title: Optional[str] = Field(default=None, max_length=TITLE_MAX)
    text: Optional[str] = Field(default=None, max_length=MAX_TEXT)
    language: Optional[Literal["de", "en"]] = None
    patterns: Optional[List[str]] = Field(default=None, max_length=len(splitting.PATTERNS))

    @field_validator("title")
    @classmethod
    def _t(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else _title(v)


class SplitRunIn(BaseModel):
    provider_id: int
    privacy_ack: bool = False


# ---------------------------------------------------------------------------
# Ausgabe
# ---------------------------------------------------------------------------

def _runs(db: Session, split_id: int) -> List[StorySplitRun]:
    runs = db.query(StorySplitRun).filter(StorySplitRun.split_id == split_id).order_by(StorySplitRun.id.desc()).all()
    for run in runs:
        split_run.mark_interrupted(db, run)
    return runs


def _node_counts(db: Session, run_id: int) -> dict:
    counts: dict = {}
    for (status,) in db.query(StorySplitNode.status).filter(StorySplitNode.run_id == run_id):
        counts[status] = counts.get(status, 0) + 1
    return counts


def _run_summary(db: Session, run: StorySplitRun) -> dict:
    counts = _node_counts(db, run.id)
    return {"id": run.id, "split_id": run.split_id, "provider_name": run.provider_name, "model": run.model,
            "language": run.language, "status": run.status, "error_code": run.error_code,
            "failed_step": run.failed_step, "step_count": run.step_count,
            "steps_done": len(json.loads(run.steps_json or "[]")), "total_tokens": run.total_tokens,
            "created_by_name": run.created_by_name, "created_at": _iso(run.created_at),
            "started_at": _iso(run.started_at), "finished_at": _iso(run.finished_at),
            "step_started_at": _iso(run.step_started_at), "chain_version": run.chain_version,
            "split_needed": run.split_needed, "part_count": sum(counts.values()),
            "open_count": counts.get("open", 0), "accepted_count": counts.get("accepted", 0),
            "rejected_count": counts.get("rejected", 0)}


def _node_out(n: StorySplitNode) -> dict:
    return {"id": n.id, "parent_id": n.parent_id, "position": n.position, "ref": n.ref, "title": n.title,
            "text": n.text, "pattern": n.pattern, "rationale": n.rationale,
            "ratings": json.loads(n.ratings_json or "{}"), "depends_on": json.loads(n.depends_on_json or "[]"),
            "origin": n.origin, "status": n.status, "reviewed_by_name": n.reviewed_by_name,
            "reviewed_at": _iso(n.reviewed_at), "reject_reason": n.reject_reason, "reject_note": n.reject_note}


def _run_full(db: Session, run: StorySplitRun) -> dict:
    out = _run_summary(db, run)
    nodes = (db.query(StorySplitNode).filter(StorySplitNode.run_id == run.id)
             .order_by(StorySplitNode.parent_id.isnot(None), StorySplitNode.parent_id, StorySplitNode.position,
                       StorySplitNode.id).all())
    chain_changed = None
    if run.chain_version:
        steps, is_default = ai_chain.load_chain(db, "split")
        chain_changed = ai_chain.fingerprint(db, steps, is_default, run.language, run.provider_id) != run.chain_version
    out.update({"input_text": run.input_text, "patterns": json.loads(run.patterns_json or "[]"),
                "steps": json.loads(run.steps_json or "[]"), "ratings": json.loads(run.ratings_json or "{}"),
                "assessment": run.assessment, "summary": run.summary, "nodes": [_node_out(n) for n in nodes],
                "chain_changed": chain_changed})
    return out


def _split_out(db: Session, s: StorySplit, with_runs: bool = False) -> dict:
    runs = _runs(db, s.id)
    out = {"id": s.id, "title": s.title, "text": s.text, "language": s.language,
           "patterns": json.loads(s.patterns_json or "[]"), "source_kind": s.source_kind,
           "source_review_id": s.source_review_id, "source_item_id": s.source_item_id,
           "source_analysis_id": s.source_analysis_id, "source_requirement_id": s.source_requirement_id,
           "source_label": s.source_label, "created_by_name": s.created_by_name,
           "created_at": _iso(s.created_at), "updated_at": _iso(s.updated_at),
           "running": any(r.status in ("queued", "running") for r in runs),
           "last_run": _run_summary(db, runs[0]) if runs else None}
    if with_runs:
        out["runs"] = [_run_summary(db, r) for r in runs]
    return out


def _get_split(db: Session, split_id: int) -> StorySplit:
    s = db.get(StorySplit, split_id)
    if s is None:
        raise _err(404, "split_not_found")
    return s


def _get_run(db: Session, split_id: int, run_id: int) -> StorySplitRun:
    run = db.get(StorySplitRun, run_id)
    if run is None or run.split_id != split_id:
        raise _err(404, "run_not_found")
    return run


def _ensure_idle(db: Session, split_id: int) -> None:
    if any(r.status in ("queued", "running") for r in _runs(db, split_id)):
        raise _err(409, "run_already_running")


def _delete_runs(db: Session, run_ids: List[int]) -> None:
    if run_ids:
        db.query(StorySplitNode).filter(StorySplitNode.run_id.in_(run_ids)).delete(synchronize_session=False)
        db.query(StorySplitRun).filter(StorySplitRun.id.in_(run_ids)).delete(synchronize_session=False)


# ---------------------------------------------------------------------------
# Zerlegungen
# ---------------------------------------------------------------------------

@router.get("/splits")
def list_splits(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list:
    rows = db.query(StorySplit).order_by(StorySplit.updated_at.desc(), StorySplit.id.desc()).all()
    return [_split_out(db, s) for s in rows]


@router.post("/splits", status_code=201)
def create_split(payload: SplitIn, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> dict:
    if payload.review_item_id is not None and payload.requirement_id is not None:
        raise _err(422, "split_source_ambiguous")
    s = StorySplit(source_kind="text", created_by=user.id, created_by_name=user.username)
    text, title, language = payload.text, payload.title, payload.language
    if payload.review_item_id is not None:
        item = db.get(ReviewItem, payload.review_item_id)
        if item is None:
            raise _err(404, "review_item_not_found")
        review = db.get(Review, item.review_id)
        text = item.text
        title = title or (f"{item.key} {item.title}".strip() if item.key else item.title)
        language = language or (review.language if review else None)
        s.source_kind, s.source_review_id, s.source_item_id = "review_item", item.review_id, item.id
        s.source_label = review.title[:TITLE_MAX] if review else None
    elif payload.requirement_id is not None:
        req = db.get(AiRequirement, payload.requirement_id)
        if req is None:
            raise _err(404, "requirement_not_found")
        analysis = db.get(AiAnalysis, req.analysis_id)
        text = req.text
        title = title or (f"{req.key} {req.title}".strip() if req.key else req.title)
        language = language or ((analysis.language or "de")[:2] if analysis else None)
        s.source_kind, s.source_analysis_id, s.source_requirement_id = "requirement", req.analysis_id, req.id
        s.source_label = analysis.title[:TITLE_MAX] if analysis else None
    if not text.strip():
        raise _err(422, "requirement_empty")
    if len(text) > MAX_TEXT:
        raise _err(422, "requirement_too_long", str(MAX_TEXT))
    s.text = text
    s.title = _title(title) or _auto_title(text)
    s.language = language if language in ("de", "en") else "de"
    s.patterns_json = json.dumps(_patterns(payload.patterns))
    db.add(s)
    db.commit()
    db.refresh(s)
    return _split_out(db, s, with_runs=True)


@router.get("/splits/{split_id}")
def get_split(split_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    return _split_out(db, _get_split(db, split_id), with_runs=True)


@router.put("/splits/{split_id}")
def update_split(split_id: int, payload: SplitUpdateIn, db: Session = Depends(get_db),
                 _: User = Depends(require_writer)) -> dict:
    s = _get_split(db, split_id)
    _ensure_idle(db, split_id)
    if payload.text is not None:
        if not payload.text.strip():
            raise _err(422, "requirement_empty")
        s.text = payload.text
    if payload.title is not None:
        s.title = payload.title or _auto_title(s.text)
    if payload.language is not None:
        s.language = payload.language
    if payload.patterns is not None:
        s.patterns_json = json.dumps(_patterns(payload.patterns))
    s.updated_at = datetime.now(timezone.utc)
    db.commit()
    return _split_out(db, s, with_runs=True)


@router.delete("/splits/{split_id}", status_code=204)
def delete_split(split_id: int, db: Session = Depends(get_db), _: User = Depends(require_writer)) -> None:
    s = _get_split(db, split_id)
    _ensure_idle(db, split_id)
    _delete_runs(db, [r.id for r in _runs(db, split_id)])
    db.delete(s)
    db.commit()


# ---------------------------------------------------------------------------
# Laeufe
# ---------------------------------------------------------------------------

@router.post("/splits/{split_id}/runs", status_code=202)
def start_run(split_id: int, payload: SplitRunIn, db: Session = Depends(get_db),
              user: User = Depends(require_writer)) -> dict:
    """Story zerlegen lassen; der Lauf arbeitet im Hintergrund."""
    s = _get_split(db, split_id)
    provider = _usable_provider(db, user, payload.provider_id, payload.privacy_ack)
    _ensure_idle(db, split_id)
    steps, is_default = ai_chain.load_chain(db, "split")
    run = StorySplitRun(split_id=s.id, input_text=s.text, patterns_json=s.patterns_json, provider_id=provider.id,
                        provider_name=provider.name, model=provider.model, language=s.language, status="queued",
                        step_count=len(steps),
                        chain_version=ai_chain.fingerprint(db, steps, is_default, s.language, provider.id),
                        created_by=user.id, created_by_name=user.username)
    db.add(run)
    s.updated_at = datetime.now(timezone.utc)
    db.commit()
    split_run.start(run.id, user.id)
    db.refresh(run)
    return _run_summary(db, run)


@router.get("/splits/{split_id}/runs/{run_id}")
def get_run(split_id: int, run_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    run = _get_run(db, split_id, run_id)
    split_run.mark_interrupted(db, run)
    return _run_full(db, run)


@router.delete("/splits/{split_id}/runs/{run_id}", status_code=204)
def delete_run(split_id: int, run_id: int, db: Session = Depends(get_db), _: User = Depends(require_writer)) -> None:
    run = _get_run(db, split_id, run_id)
    split_run.mark_interrupted(db, run)
    if run.status in ("queued", "running"):
        raise _err(409, "run_already_running")
    _delete_runs(db, [run.id])
    db.commit()
