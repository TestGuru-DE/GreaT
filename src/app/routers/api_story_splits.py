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

Teil-Stories eines Laufs (pruefen und bearbeiten, Admin/Editor):
- POST   /api/reviews/splits/{split_id}/runs/{run_id}/nodes          eigene Teil-Story anlegen (gilt als angenommen)
- POST   /api/reviews/splits/{split_id}/runs/{run_id}/nodes/review   mehrere auf einmal pruefen
- PUT    /api/reviews/splits/{split_id}/nodes/{node_id}              pruefen (Status, Ablehnungsgrund) und bearbeiten
- POST   /api/reviews/splits/{split_id}/nodes/{node_id}/move         Eltern und Position aendern
- DELETE /api/reviews/splits/{split_id}/nodes/{node_id}              loeschen (mit kleinen Stories darunter)

Ergebnis weiterverwenden:
- POST   /api/reviews/splits/{split_id}/runs/{run_id}/adopt    angenommene Teil-Stories in ein Review (flach,
                                                                 als User Stories) oder eine Analyse (als Baum)
                                                                 uebernehmen; bestehend oder neu (Admin/Editor)
- GET    /api/reviews/splits/{split_id}/runs/{run_id}/export   Export als Markdown, CSV (Jira) oder JSON
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..ai import chain as ai_chain
from ..api_token_guard import reject_api_tokens
from ..auth_deps import get_current_user, require_writer
from ..database import get_db
from ..export_utils import content_disposition
from ..models.ai import AiAnalysis, AiRequirement
from ..models.auth import User
from ..models.review import Review, ReviewItem, StorySplit, StorySplitNode, StorySplitRun
from ..name_validation import reject_control_chars
from ..review import split_export, split_run, splitting
from .api_ai_analysis import MAX_REQUIREMENTS, _req_count, _usable_provider
from .api_reviews import MAX_ITEMS

# Nur in der Oberflaeche: vertrauliche Anforderungstexte sind fuer API-Tokens gesperrt
router = APIRouter(prefix="/api/reviews", tags=["reviews"], dependencies=[Depends(reject_api_tokens)])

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


def _clean_text(v: Optional[str]) -> Optional[str]:
    return None if v is None else reject_control_chars(v).strip()


class NodeIn(BaseModel):
    status: Optional[Literal["open", "accepted", "rejected"]] = None
    reject_reason: Optional[Literal["", "wrong", "duplicate", "irrelevant", "no_source"]] = None
    reject_note: Optional[str] = Field(default=None, max_length=500)
    title: Optional[str] = Field(default=None, max_length=TITLE_MAX)
    text: Optional[str] = Field(default=None, max_length=split_run.TEXT_MAX)
    pattern: Optional[str] = Field(default=None, max_length=20)
    depends_on: Optional[List[int]] = Field(default=None, max_length=100)

    @field_validator("reject_note")
    @classmethod
    def _note(cls, v: Optional[str]) -> Optional[str]:
        return _clean_text(v)

    @field_validator("title")
    @classmethod
    def _t(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else _title(v)


class NodeCreateIn(BaseModel):
    parent_id: Optional[int] = None
    title: str = Field(min_length=1, max_length=TITLE_MAX)
    text: str = Field(default="", max_length=split_run.TEXT_MAX)
    pattern: str = Field(default="other", max_length=20)

    @field_validator("title")
    @classmethod
    def _t(cls, v: str) -> str:
        return _title(v)


class NodesReviewIn(BaseModel):
    status: Literal["open", "accepted", "rejected"]
    ids: Optional[List[int]] = Field(default=None, max_length=1000)
    only_open: bool = False


class MoveIn(BaseModel):
    parent_id: Optional[int] = None          # leer = Story direkt unter der Ausgangs-Story
    position: int = Field(ge=0, le=1000)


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
                 user: User = Depends(require_writer)) -> dict:
    s = _get_split(db, split_id)
    # Story, Titel und Muster aendern nur Ersteller oder Admin
    if user.role != "admin" and s.created_by != user.id:
        raise _err(403, "split_change_forbidden")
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
def delete_split(split_id: int, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> None:
    s = _get_split(db, split_id)
    if user.role != "admin" and s.created_by != user.id:
        raise _err(403, "split_delete_forbidden")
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


# ---------------------------------------------------------------------------
# Teil-Stories pruefen und bearbeiten
# ---------------------------------------------------------------------------

MAX_PARTS = 80


def _pattern(v: str) -> str:
    p = str(v or "").strip().lower()
    if p != splitting.OTHER and p not in splitting.PATTERNS:
        raise _err(422, "split_pattern_unknown", p[:50])
    return p or splitting.OTHER


def _done_run(db: Session, split_id: int, run_id: int) -> StorySplitRun:
    run = _get_run(db, split_id, run_id)
    if run.status != "done":
        raise _err(409, "run_not_done")
    return run


def _get_node(db: Session, split_id: int, node_id: int) -> tuple[StorySplitNode, StorySplitRun]:
    n = db.get(StorySplitNode, node_id)
    run = db.get(StorySplitRun, n.run_id) if n else None
    if n is None or run is None or run.split_id != split_id:
        raise _err(404, "split_node_not_found")
    return n, run


def _siblings(db: Session, run_id: int, parent_id: Optional[int]) -> List[StorySplitNode]:
    return (db.query(StorySplitNode).filter(StorySplitNode.run_id == run_id, StorySplitNode.parent_id == parent_id)
            .order_by(StorySplitNode.position, StorySplitNode.id).all())


def _renumber(nodes: List[StorySplitNode]) -> None:
    for i, n in enumerate(nodes):
        n.position = i


def _level1_parent(db: Session, run: StorySplitRun, parent_id: Optional[int]) -> Optional[StorySplitNode]:
    """Elter muss zum Lauf gehoeren und eine Story auf Ebene 1 sein (hoechstens zwei Ebenen)."""
    if parent_id is None:
        return None
    parent = db.get(StorySplitNode, parent_id)
    if parent is None or parent.run_id != run.id:
        raise _err(404, "split_node_not_found")
    if parent.parent_id is not None:
        raise _err(422, "split_too_deep")
    return parent


def _set_status(n: StorySplitNode, status: str, reviewer: str) -> None:
    """Status mit Pruefnachweis setzen; "open" loescht Nachweis und Ablehnungsgrund."""
    if n.status == status:
        return
    n.status = status
    if status == "open":
        n.reviewed_by_name = n.reviewed_at = None
    else:
        n.reviewed_by_name, n.reviewed_at = reviewer, datetime.now(timezone.utc).replace(tzinfo=None)
    if status != "rejected":
        n.reject_reason = n.reject_note = None


@router.post("/splits/{split_id}/runs/{run_id}/nodes", status_code=201)
def create_node(split_id: int, run_id: int, payload: NodeCreateIn, db: Session = Depends(get_db),
                user: User = Depends(require_writer)) -> dict:
    """Eigene Teil-Story ergaenzen; sie gilt als angenommen."""
    run = _done_run(db, split_id, run_id)
    parent = _level1_parent(db, run, payload.parent_id)
    if db.query(StorySplitNode).filter(StorySplitNode.run_id == run.id).count() >= MAX_PARTS:
        raise _err(422, "split_too_many_parts", str(MAX_PARTS))
    n = StorySplitNode(run_id=run.id, parent_id=parent.id if parent else None,
                       position=len(_siblings(db, run.id, parent.id if parent else None)),
                       title=payload.title, text=_clean_text(payload.text) or "", pattern=_pattern(payload.pattern),
                       origin="user")
    _set_status(n, "accepted", user.username)
    db.add(n)
    db.flush()
    n.ref = f"U{n.id}"
    db.commit()
    return _run_full(db, run)


@router.post("/splits/{split_id}/runs/{run_id}/nodes/review")
def review_nodes(split_id: int, run_id: int, payload: NodesReviewIn, db: Session = Depends(get_db),
                 user: User = Depends(require_writer)) -> dict:
    """Mehrere Teil-Stories eines Laufs auf einmal pruefen (z. B. "Alle annehmen")."""
    run = _done_run(db, split_id, run_id)
    q = db.query(StorySplitNode).filter(StorySplitNode.run_id == run.id)
    if payload.ids is not None:
        q = q.filter(StorySplitNode.id.in_(payload.ids))
    for n in q.all():
        if payload.only_open and n.status != "open":
            continue
        _set_status(n, payload.status, user.username)
    db.commit()
    return _run_full(db, run)


@router.put("/splits/{split_id}/nodes/{node_id}")
def update_node(split_id: int, node_id: int, payload: NodeIn, db: Session = Depends(get_db),
                user: User = Depends(require_writer)) -> dict:
    n, run = _get_node(db, split_id, node_id)
    if payload.title is not None:
        if not payload.title:
            raise _err(422, "split_title_empty")
        n.title = payload.title
    if payload.text is not None:
        n.text = _clean_text(payload.text) or ""
    if payload.pattern is not None:
        n.pattern = _pattern(payload.pattern)
    if payload.depends_on is not None:
        ids = {x.id for x in db.query(StorySplitNode.id).filter(StorySplitNode.run_id == run.id)}
        n.depends_on_json = json.dumps([i for i in dict.fromkeys(payload.depends_on) if i in ids and i != n.id])
    if payload.status is not None:
        _set_status(n, payload.status, user.username)
    if n.status == "rejected":
        if payload.reject_reason is not None:
            n.reject_reason = payload.reject_reason or None
        if payload.reject_note is not None:
            n.reject_note = payload.reject_note or None
    db.commit()
    return _run_full(db, run)


@router.post("/splits/{split_id}/nodes/{node_id}/move")
def move_node(split_id: int, node_id: int, payload: MoveIn, db: Session = Depends(get_db),
              _: User = Depends(require_writer)) -> dict:
    """Teil-Story unter eine andere Story auf Ebene 1 haengen, nach Ebene 1 holen oder umsortieren."""
    n, run = _get_node(db, split_id, node_id)
    if payload.parent_id == n.id:
        raise _err(422, "split_too_deep")
    parent = _level1_parent(db, run, payload.parent_id)
    if parent is not None and _siblings(db, run.id, n.id):
        raise _err(422, "split_too_deep")          # Story mit kleinen Stories bleibt auf Ebene 1
    old_parent = n.parent_id
    new_parent = parent.id if parent else None
    old = [x for x in _siblings(db, run.id, old_parent) if x.id != n.id]
    target = old if old_parent == new_parent else [x for x in _siblings(db, run.id, new_parent) if x.id != n.id]
    target.insert(min(payload.position, len(target)), n)
    n.parent_id = new_parent
    _renumber(target)
    if old_parent != new_parent:
        _renumber(old)
    db.commit()
    return _run_full(db, run)


@router.delete("/splits/{split_id}/nodes/{node_id}")
def delete_node(split_id: int, node_id: int, db: Session = Depends(get_db),
                _: User = Depends(require_writer)) -> dict:
    """Teil-Story mit ihren kleinen Stories loeschen; Abhaengigkeiten darauf entfallen."""
    n, run = _get_node(db, split_id, node_id)
    gone = {n.id} | {x.id for x in _siblings(db, run.id, n.id)}
    parent_id = n.parent_id
    db.query(StorySplitNode).filter(StorySplitNode.id.in_(gone)).delete(synchronize_session=False)
    for x in db.query(StorySplitNode).filter(StorySplitNode.run_id == run.id):
        deps = json.loads(x.depends_on_json or "[]")
        if any(d in gone for d in deps):
            x.depends_on_json = json.dumps([d for d in deps if d not in gone])
    _renumber(_siblings(db, run.id, parent_id))
    db.commit()
    return _run_full(db, run)


# ---------------------------------------------------------------------------
# Uebernahme und Export
# ---------------------------------------------------------------------------

class AdoptIn(BaseModel):
    target: Literal["review", "analysis"]
    target_id: Optional[int] = None               # leer = neues Review bzw. neue Analyse anlegen
    title: str = Field(default="", max_length=200)  # Titel fuer ein neues Ziel (sonst Titel der Zerlegung)


@router.post("/splits/{split_id}/runs/{run_id}/adopt", status_code=201)
def adopt_parts(split_id: int, run_id: int, payload: AdoptIn, db: Session = Depends(get_db),
                user: User = Depends(require_writer)) -> dict:
    """Angenommene Teil-Stories uebernehmen: ins Review als User Stories (flach, Kennung = Ref),
    in die Analyse als Baum unter einer Gruppe mit dem Titel der Zerlegung."""
    s = _get_split(db, split_id)
    run = _done_run(db, split_id, run_id)
    nodes = db.query(StorySplitNode).filter(StorySplitNode.run_id == run.id).all()
    parts = split_export.tree(nodes, only_accepted=True)
    count = sum(1 for _ in split_export.flat(parts))
    if not count:
        raise _err(422, "split_nothing_accepted")
    title = _title(payload.title)[:200] or s.title[:200]
    source = s.title[:255]
    now = datetime.now(timezone.utc)
    if payload.target == "review":
        if payload.target_id is None:
            r = Review(title=title, language=s.language, created_by=user.id, created_by_name=user.username)
            db.add(r)
            db.flush()
        else:
            r = db.get(Review, payload.target_id)
            if r is None:
                raise _err(404, "review_not_found")
        start = db.query(func.count(ReviewItem.id)).filter(ReviewItem.review_id == r.id).scalar() or 0
        if start + count > MAX_ITEMS:
            raise _err(422, "split_target_full", str(MAX_ITEMS))
        for i, (p, _level) in enumerate(split_export.flat(parts)):
            n = p.node
            db.add(ReviewItem(review_id=r.id, position=start + i, key=n.ref[:100], title=n.title[:300],
                              text=n.text.strip() or n.title, item_type="user_story", type_auto=False,
                              source_name=source, source_kind="split", source_ref=n.ref[:200]))
        r.updated_at = now
        db.commit()
        return {"target": "review", "target_id": r.id, "title": r.title, "added": count}
    if payload.target_id is None:
        a = AiAnalysis(title=title, language=s.language, created_by=user.id, created_by_name=user.username)
        db.add(a)
        db.flush()
    else:
        a = db.get(AiAnalysis, payload.target_id)
        if a is None:
            raise _err(404, "analysis_not_found")
    if _req_count(db, a.id) + count + 1 > MAX_REQUIREMENTS:
        raise _err(422, "split_target_full", str(MAX_REQUIREMENTS))
    top = db.query(func.count(AiRequirement.id)).filter(AiRequirement.analysis_id == a.id,
                                                       AiRequirement.parent_id.is_(None)).scalar() or 0
    group = AiRequirement(analysis_id=a.id, parent_id=None, position=top, title=s.title[:300], text="",
                          source_kind="group", source_name=None)
    db.add(group)
    db.flush()

    def add(p: split_export.Part, parent_id: int, pos: int) -> None:
        n = p.node
        r = AiRequirement(analysis_id=a.id, parent_id=parent_id, position=pos, key=n.ref[:100], title=n.title[:300],
                          text=n.text.strip() or n.title, source_name=source, source_kind="split",
                          source_ref=n.ref[:200])
        db.add(r)
        db.flush()
        for j, c in enumerate(p.children):
            add(c, r.id, j)

    for i, p in enumerate(parts):
        add(p, group.id, i)
    a.updated_at = now
    db.commit()
    return {"target": "analysis", "target_id": a.id, "title": a.title, "added": count}


def _export_name(s: StorySplit, ext: str) -> str:
    base = "".join(c if c.isalnum() or c in "-_" else "-" for c in s.title).strip("-")[:60] or "split"
    return f"story-splitting-{base}.{ext}"


@router.get("/splits/{split_id}/runs/{run_id}/export")
def export_run(split_id: int, run_id: int, format: Literal["md", "csv", "json"] = Query("md"),
               scope: Literal["accepted", "all"] = Query("accepted"), db: Session = Depends(get_db),
               _: User = Depends(get_current_user)) -> Response:
    """Ausgangs-Story, Bewertung und Teil-Stories (nur angenommene oder alle) als Datei."""
    s = _get_split(db, split_id)
    run = _done_run(db, split_id, run_id)
    nodes = db.query(StorySplitNode).filter(StorySplitNode.run_id == run.id).all()
    only = scope == "accepted"
    if format == "csv":
        body, media = split_export.csv_text(s, run, nodes, only), "text/csv; charset=utf-8"
    elif format == "json":
        body = json.dumps(split_export.json_data(s, run, nodes, only), ensure_ascii=False, indent=2).encode("utf-8")
        media = "application/json"
    else:
        body, media = split_export.markdown(s, run, nodes, only).encode("utf-8"), "text/markdown; charset=utf-8"
    return Response(content=body, media_type=media,
                    headers={"Content-Disposition": content_disposition(_export_name(s, format))})
