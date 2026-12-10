"""Anforderungs-Analyse: Analysen, Import von Anforderungen, Zusammenfassen und Zerlegen.

Lesen: alle angemeldeten Benutzer. Aendern: Admin und Editor. Analyse loeschen: Ersteller oder Admin.
Nur in der Oberflaeche (Pfad /api/ai ist fuer API-Tokens gesperrt).

- GET    /api/ai/analyses                                   Liste
- POST   /api/ai/analyses                                   anlegen
- GET    /api/ai/analyses/{analysis_id}                     Analyse mit Anforderungsbaum
- PUT    /api/ai/analyses/{analysis_id}                     Titel, Beschreibung, Sprache
- DELETE /api/ai/analyses/{analysis_id}                     loeschen
- POST   /api/ai/analyses/{analysis_id}/import/text         eingefuegten Text uebernehmen
- POST   /api/ai/analyses/{analysis_id}/import/file         Datei importieren (txt, md, feature, docx, pdf, csv, xlsx)
- PUT    /api/ai/analyses/{analysis_id}/requirements/{req_id}          Titel, Kennung, Text aendern
- DELETE /api/ai/analyses/{analysis_id}/requirements/{req_id}          mit Unterpunkten loeschen
- POST   /api/ai/analyses/{analysis_id}/requirements/merge             Geschwister zu einer Story zusammenfassen
- POST   /api/ai/analyses/{analysis_id}/requirements/{req_id}/split    Anforderung in Teile zerlegen
- POST   /api/ai/analyses/{analysis_id}/requirements/{req_id}/ungroup  Gruppe aufloesen
- POST   /api/ai/analyses/{analysis_id}/requirements/{req_id}/move     nach oben/unten
- POST   /api/ai/analyses/{analysis_id}/runs                KI-Analyse einer oder mehrerer Anforderungen starten (Hintergrund)
- GET    /api/ai/analyses/{analysis_id}/runs                Laeufe der Analyse
- GET    /api/ai/analyses/{analysis_id}/runs/{run_id}       Lauf mit Text, Dialog, Fragen und Vorschlaegen
- DELETE /api/ai/analyses/{analysis_id}/runs/{run_id}       Lauf loeschen
- POST   /api/ai/analyses/{analysis_id}/runs/{run_id}/rules Regeln ableiten (zweiter Schritt, Hintergrund)
- PUT    /api/ai/analyses/{analysis_id}/suggestions/{suggestion_id}  Vorschlag annehmen/ablehnen/bearbeiten
- POST   /api/ai/analyses/{analysis_id}/runs/{run_id}/suggestions/review  mehrere Vorschlaege auf einmal pruefen
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..ai import analysis_run, importer
from ..ai import transfer as ai_transfer
from ..ai import chain as ai_chain
from ..ai import providers as prov
from ..ai import service as ai_service
from ..auth_deps import get_current_user, require_writer
from ..database import get_db
from .. import models
from ..models.ai import AiAnalysis, AiProvider, AiRequirement, AiRun, AiSuggestion, AiTrace
from ..name_validation import find_project_by_name
from ..project_access import can_read, can_write, grant
from ..models.auth import User
from ..name_validation import reject_control_chars

router = APIRouter(prefix="/api/ai/analyses", tags=["ai-analysis"])

MAX_REQUIREMENTS = 5000
MAX_TEXT = 200_000


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

def _clean_title(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("darf nicht leer sein")
    reject_control_chars(v)
    return v


class AnalysisIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=5000)
    language: Literal["de", "en"] = "de"

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _clean_title(v)


class TextImportIn(BaseModel):
    title: str = Field(default="", max_length=300)
    text: str = Field(min_length=1, max_length=importer.MAX_TOTAL_CHARS)
    mode: Literal["auto", "whole", "paragraphs"] = "whole"


class RequirementIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    key: Optional[str] = Field(default=None, max_length=100)
    text: str = Field(default="", max_length=MAX_TEXT)

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _clean_title(v)

    @field_validator("key")
    @classmethod
    def _key(cls, v: Optional[str]) -> Optional[str]:
        v = (v or "").strip()
        if v:
            reject_control_chars(v)
        return v or None


class MergeIn(BaseModel):
    ids: List[int] = Field(min_length=2, max_length=500)
    title: str = Field(min_length=1, max_length=300)

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _clean_title(v)


class PartIn(BaseModel):
    title: str = Field(default="", max_length=300)
    text: str = Field(min_length=1, max_length=MAX_TEXT)


class SplitIn(BaseModel):
    parts: List[PartIn] = Field(min_length=2, max_length=200)


class MoveIn(BaseModel):
    direction: Literal["up", "down"]


# ---------------------------------------------------------------------------
# Hilfen
# ---------------------------------------------------------------------------

def _err(status: int, code: str, detail: str = "") -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "detail": detail})


def _get_analysis(db: Session, analysis_id: int) -> AiAnalysis:
    a = db.get(AiAnalysis, analysis_id)
    if not a:
        raise _err(404, "analysis_not_found")
    return a


def _get_req(db: Session, analysis_id: int, req_id: int) -> AiRequirement:
    r = db.get(AiRequirement, req_id)
    if not r or r.analysis_id != analysis_id:
        raise _err(404, "requirement_not_found")
    return r


def _iso(dt) -> Optional[str]:
    return dt.isoformat() if isinstance(dt, datetime) else dt


def _req_count(db: Session, analysis_id: int) -> int:
    return db.query(func.count(AiRequirement.id)).filter(AiRequirement.analysis_id == analysis_id).scalar() or 0


def _analysis_out(db: Session, a: AiAnalysis, with_requirements: bool = False) -> dict:
    out = {
        "id": a.id, "title": a.title, "description": a.description, "language": a.language,
        "created_by": a.created_by, "created_by_name": a.created_by_name,
        "created_at": _iso(a.created_at), "updated_at": _iso(a.updated_at),
        "requirement_count": _req_count(db, a.id),
    }
    if with_requirements:
        rows = (db.query(AiRequirement).filter(AiRequirement.analysis_id == a.id)
                .order_by(AiRequirement.parent_id.is_(None).desc(), AiRequirement.parent_id,
                          AiRequirement.position, AiRequirement.id).all())
        out["requirements"] = [{
            "id": r.id, "parent_id": r.parent_id, "position": r.position, "key": r.key, "title": r.title,
            "text": r.text, "source_name": r.source_name, "source_kind": r.source_kind, "source_ref": r.source_ref,
        } for r in rows]
    return out


def _siblings(db: Session, analysis_id: int, parent_id: Optional[int]) -> List[AiRequirement]:
    return (db.query(AiRequirement)
            .filter(AiRequirement.analysis_id == analysis_id, AiRequirement.parent_id == parent_id)
            .order_by(AiRequirement.position, AiRequirement.id).all())


def _renumber(items: List[AiRequirement]) -> None:
    for i, r in enumerate(items):
        r.position = i


def _children(db: Session, req: AiRequirement) -> List[AiRequirement]:
    return _siblings(db, req.analysis_id, req.id)


def effective_text(db: Session, req: AiRequirement) -> str:
    """Text einer Anforderung samt Unterpunkten (fuer die Analyse)."""
    parts = [req.text.strip()] if req.text.strip() else []
    for c in _children(db, req):
        sub = effective_text(db, c)
        if sub:
            parts.append(f"{c.title}\n{sub}" if c.title else sub)
    return "\n\n".join(parts)


def _selection_roots(db: Session, reqs: List[AiRequirement]) -> List[AiRequirement]:
    """Ausgewaehlte Anforderungen ohne solche, deren Gruppe schon ausgewaehlt ist (die gehen mit),
    in der Reihenfolge der Gliederung."""
    chosen = {r.id for r in reqs}
    by_id = {r.id: r for r in db.query(AiRequirement).filter(AiRequirement.analysis_id == reqs[0].analysis_id)}

    def path(r: AiRequirement) -> list:
        out = []
        while r is not None:
            out.append(r.position or 0)
            r = by_id.get(r.parent_id) if r.parent_id else None
        return out[::-1]

    def covered(r: AiRequirement) -> bool:
        p = by_id.get(r.parent_id) if r.parent_id else None
        while p is not None:
            if p.id in chosen:
                return True
            p = by_id.get(p.parent_id) if p.parent_id else None
        return False

    return sorted((r for r in reqs if not covered(r)), key=path)


def _touch(a: AiAnalysis) -> None:
    a.updated_at = datetime.now(timezone.utc)


def _store(db: Session, a: AiAnalysis, items: List[importer.Item], source_name: str, source_kind: str) -> int:
    """Importierten Baum ans Ende der Analyse anhaengen; liefert die Zahl neuer Anforderungen."""
    new = importer.count_items(items)
    if _req_count(db, a.id) + new > MAX_REQUIREMENTS:
        raise _err(422, "import_failed", f"too_many_items:{MAX_REQUIREMENTS}")
    for it in _flatten_check(items):
        if len(it.text) > MAX_TEXT:
            raise _err(422, "import_failed", f"too_much_text:{MAX_TEXT}")
    start = len(_siblings(db, a.id, None))

    def add(item: importer.Item, parent_id: Optional[int], pos: int) -> None:
        r = AiRequirement(analysis_id=a.id, parent_id=parent_id, position=pos, key=item.key,
                          title=(item.title or "")[:300], text=item.text, source_name=source_name[:255],
                          source_kind=source_kind, source_ref=(item.source_ref or None) and item.source_ref[:200])
        db.add(r)
        db.flush()
        for i, c in enumerate(item.children):
            add(c, r.id, i)

    for i, it in enumerate(items):
        add(it, None, start + i)
    _touch(a)
    db.commit()
    return new


def _flatten_check(items: List[importer.Item]):
    for it in items:
        yield it
        yield from _flatten_check(it.children)


# ---------------------------------------------------------------------------
# Analysen
# ---------------------------------------------------------------------------

@router.get("")
def list_analyses(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list:
    return [_analysis_out(db, a) for a in db.query(AiAnalysis).order_by(AiAnalysis.updated_at.desc(), AiAnalysis.id.desc())]


@router.post("", status_code=201)
def create_analysis(payload: AnalysisIn, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> dict:
    a = AiAnalysis(title=payload.title, description=payload.description, language=payload.language,
                   created_by=user.id, created_by_name=user.username)
    db.add(a)
    db.commit()
    db.refresh(a)
    return _analysis_out(db, a, with_requirements=True)


@router.get("/{analysis_id}")
def get_analysis(analysis_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    return _analysis_out(db, _get_analysis(db, analysis_id), with_requirements=True)


@router.put("/{analysis_id}")
def update_analysis(analysis_id: int, payload: AnalysisIn, db: Session = Depends(get_db),
                    _: User = Depends(require_writer)) -> dict:
    a = _get_analysis(db, analysis_id)
    a.title, a.description, a.language = payload.title, payload.description, payload.language
    _touch(a)
    db.commit()
    return _analysis_out(db, a, with_requirements=True)


@router.delete("/{analysis_id}", status_code=204)
def delete_analysis(analysis_id: int, db: Session = Depends(get_db), user: User = Depends(require_writer)) -> None:
    a = _get_analysis(db, analysis_id)
    if user.role != "admin" and a.created_by != user.id:
        raise _err(403, "analysis_delete_forbidden")
    if any(analysis_run.is_active(r.id) for r in db.query(AiRun).filter(AiRun.analysis_id == a.id,
                                                                          AiRun.status == "running")):
        raise _err(409, "run_already_running")
    run_ids = [r.id for r in db.query(AiRun.id).filter(AiRun.analysis_id == a.id)]
    if run_ids:
        db.query(AiSuggestion).filter(AiSuggestion.run_id.in_(run_ids)).delete(synchronize_session=False)
        db.query(AiRun).filter(AiRun.id.in_(run_ids)).delete(synchronize_session=False)
    db.query(AiRequirement).filter(AiRequirement.analysis_id == a.id).delete(synchronize_session=False)
    db.delete(a)
    db.commit()


# ---------------------------------------------------------------------------
# Import
# ---------------------------------------------------------------------------

@router.post("/{analysis_id}/import/text")
def import_text(analysis_id: int, payload: TextImportIn, db: Session = Depends(get_db),
                _: User = Depends(require_writer)) -> dict:
    a = _get_analysis(db, analysis_id)
    try:
        items = importer.parse_text(payload.text, payload.title.strip(), payload.mode)
        importer.check_limits(items)
    except importer.ImportFailed as exc:
        raise _err(422, "import_failed", f"{exc.code}:{exc.detail}" if exc.detail else exc.code)
    added = _store(db, a, items, payload.title.strip() or "Text", "text")
    return {"added": added, "analysis": _analysis_out(db, a, with_requirements=True)}


@router.post("/{analysis_id}/import/file")
async def import_file(analysis_id: int, file: UploadFile = File(...),
                      mode: Literal["auto", "whole", "paragraphs"] = Form("auto"),
                      db: Session = Depends(get_db), _: User = Depends(require_writer)) -> dict:
    a = _get_analysis(db, analysis_id)
    name = (file.filename or "datei").replace("\\", "/").rsplit("/", 1)[-1][:255]
    data = await file.read(importer.MAX_FILE_BYTES + 1)
    try:
        if len(data) > importer.MAX_FILE_BYTES:
            raise importer.ImportFailed("file_too_large", str(importer.MAX_FILE_BYTES // (1024 * 1024)))
        items = importer.parse_file(name, data, mode)
        kind = importer.kind_of(name)
    except importer.ImportFailed as exc:
        raise _err(422, "import_failed", f"{exc.code}:{exc.detail}" if exc.detail else exc.code)
    added = _store(db, a, items, name, kind)
    return {"added": added, "analysis": _analysis_out(db, a, with_requirements=True)}


@router.get("/import/formats")
def formats(_: User = Depends(get_current_user)) -> dict:
    """Welche Formate diese Installation lesen kann (PDF braucht das Paket pypdf)."""
    return {"pdf": importer.pdf_available()}


# ---------------------------------------------------------------------------
# Anforderungen bearbeiten
# ---------------------------------------------------------------------------

@router.put("/{analysis_id}/requirements/{req_id}")
def update_requirement(analysis_id: int, req_id: int, payload: RequirementIn, db: Session = Depends(get_db),
                       _: User = Depends(require_writer)) -> dict:
    a = _get_analysis(db, analysis_id)
    r = _get_req(db, analysis_id, req_id)
    r.title, r.key, r.text = payload.title, payload.key, payload.text
    _touch(a)
    db.commit()
    return _analysis_out(db, a, with_requirements=True)


@router.delete("/{analysis_id}/requirements/{req_id}")
def delete_requirement(analysis_id: int, req_id: int, db: Session = Depends(get_db),
                       _: User = Depends(require_writer)) -> dict:
    a = _get_analysis(db, analysis_id)
    r = _get_req(db, analysis_id, req_id)
    parent_id = r.parent_id

    def drop(node: AiRequirement) -> None:
        for c in _children(db, node):
            drop(c)
        # Laeufe bleiben erhalten (der Text ist dort als Momentaufnahme gespeichert)
        db.query(AiRun).filter(AiRun.requirement_id == node.id).update({AiRun.requirement_id: None})
        db.delete(node)
    drop(r)
    db.flush()
    _renumber(_siblings(db, analysis_id, parent_id))
    _touch(a)
    db.commit()
    return _analysis_out(db, a, with_requirements=True)


@router.post("/{analysis_id}/requirements/merge")
def merge_requirements(analysis_id: int, payload: MergeIn, db: Session = Depends(get_db),
                       _: User = Depends(require_writer)) -> dict:
    """Mehrere Anforderungen derselben Ebene unter einer neuen Story zusammenfassen (Texte bleiben erhalten)."""
    a = _get_analysis(db, analysis_id)
    reqs = [_get_req(db, analysis_id, i) for i in dict.fromkeys(payload.ids)]
    if len(reqs) < 2:
        raise _err(422, "merge_needs_two")
    parents = {r.parent_id for r in reqs}
    if len(parents) != 1:
        raise _err(422, "merge_not_siblings")
    parent_id = parents.pop()
    siblings = _siblings(db, analysis_id, parent_id)
    chosen = {r.id for r in reqs}
    first_pos = min(i for i, s in enumerate(siblings) if s.id in chosen)
    group = AiRequirement(analysis_id=analysis_id, parent_id=parent_id, title=payload.title, text="",
                          source_kind="group", source_name=None)
    db.add(group)
    db.flush()
    members = [s for s in siblings if s.id in chosen]
    for i, m in enumerate(members):
        m.parent_id, m.position = group.id, i
    rest = [s for s in siblings if s.id not in chosen]
    rest.insert(first_pos, group)
    _renumber(rest)
    _touch(a)
    db.commit()
    return {"id": group.id, "analysis": _analysis_out(db, a, with_requirements=True)}


def _ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@router.post("/{analysis_id}/requirements/{req_id}/split")
def split_requirement(analysis_id: int, req_id: int, payload: SplitIn, db: Session = Depends(get_db),
                      _: User = Depends(require_writer)) -> dict:
    """Text einer Anforderung auf Teile verteilen; die Anforderung wird zur Gruppe der Teile.

    Die Teile muessen zusammen genau den bisherigen Text ergeben (Leerraum egal), damit nichts verloren geht.
    """
    a = _get_analysis(db, analysis_id)
    r = _get_req(db, analysis_id, req_id)
    if _children(db, r):
        raise _err(422, "split_has_children")
    if _ws(" ".join(p.text for p in payload.parts)) != _ws(r.text):
        raise _err(422, "split_text_changed")
    if _req_count(db, analysis_id) + len(payload.parts) > MAX_REQUIREMENTS:
        raise _err(422, "import_failed", f"too_many_items:{MAX_REQUIREMENTS}")
    for i, p in enumerate(payload.parts):
        title = p.title.strip() or importer._title(p.text, f"{r.title} ({i + 1})")
        reject_control_chars(title)
        db.add(AiRequirement(analysis_id=analysis_id, parent_id=r.id, position=i, title=title[:300], text=p.text.strip(),
                             source_name=r.source_name, source_kind=r.source_kind, source_ref=r.source_ref))
    r.text = ""
    _touch(a)
    db.commit()
    return _analysis_out(db, a, with_requirements=True)


@router.post("/{analysis_id}/requirements/{req_id}/ungroup")
def ungroup_requirement(analysis_id: int, req_id: int, db: Session = Depends(get_db),
                        _: User = Depends(require_writer)) -> dict:
    """Unterpunkte eine Ebene nach oben holen. Eine Gruppe ohne eigenen Text entfaellt dabei."""
    a = _get_analysis(db, analysis_id)
    r = _get_req(db, analysis_id, req_id)
    children = _children(db, r)
    if not children:
        raise _err(422, "ungroup_no_children")
    siblings = _siblings(db, analysis_id, r.parent_id)
    idx = next(i for i, s in enumerate(siblings) if s.id == r.id)
    for c in children:
        c.parent_id = r.parent_id
    keep = bool(r.text.strip())
    new_order = siblings[:idx] + ([r] if keep else []) + children + siblings[idx + 1:]
    if not keep:
        db.delete(r)
    _renumber(new_order)
    _touch(a)
    db.commit()
    return _analysis_out(db, a, with_requirements=True)


@router.post("/{analysis_id}/requirements/{req_id}/move")
def move_requirement(analysis_id: int, req_id: int, payload: MoveIn, db: Session = Depends(get_db),
                     _: User = Depends(require_writer)) -> dict:
    a = _get_analysis(db, analysis_id)
    r = _get_req(db, analysis_id, req_id)
    siblings = _siblings(db, analysis_id, r.parent_id)
    i = next(k for k, s in enumerate(siblings) if s.id == r.id)
    j = i - 1 if payload.direction == "up" else i + 1
    if 0 <= j < len(siblings):
        siblings[i], siblings[j] = siblings[j], siblings[i]
        _renumber(siblings)
        _touch(a)
        db.commit()
    return _analysis_out(db, a, with_requirements=True)



# ---------------------------------------------------------------------------
# KI-Analyse (Laeufe und Vorschlaege)
# ---------------------------------------------------------------------------

MAX_RUN_TEXT = 100_000


class RunIn(BaseModel):
    requirement_id: Optional[int] = None
    # Mehrere Anforderungen in einem Lauf (z. B. Story, Akzeptanzkriterien und Tariftabelle)
    requirement_ids: List[int] = Field(default_factory=list, max_length=200)
    provider_id: int
    privacy_ack: bool = False     # Hinweis vor dem Senden an einen Cloud-Anbieter bestaetigt


class RulesRunIn(BaseModel):
    provider_id: int
    privacy_ack: bool = False


class SuggestionIn(BaseModel):
    status: Optional[Literal["open", "accepted", "rejected"]] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=300)
    value_kind: Optional[Literal["valid", "invalid", "boundary"]] = None
    value_group: Optional[Literal["ec", "boundary"]] = None    # Aequivalenzklasse oder Grenzwert
    role: Optional[Literal["cause", "effect"]] = None          # nur Ursache/Wirkung der Entscheidungstabelle
    # Ablehnungsgrund (optional, nur bei abgelehnten Vorschlaegen); "" entfernt Grund bzw. Notiz
    reject_reason: Optional[Literal["", "wrong", "duplicate", "irrelevant", "no_source"]] = None
    reject_note: Optional[str] = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def _name(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else _clean_title(v)

    @field_validator("reject_note")
    @classmethod
    def _note(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else reject_control_chars(v).strip()


def _run_summary(db: Session, r: AiRun) -> dict:
    analysis_run.mark_interrupted(db, r)
    return {
        "id": r.id, "kind": r.kind, "source_run_id": r.source_run_id,
        "requirement_id": r.requirement_id, "requirement_title": r.requirement_title,
        "provider_name": r.provider_name, "model": r.model, "language": r.language, "status": r.status,
        "error_code": r.error_code, "failed_step": r.failed_step, "step_count": r.step_count,
        "steps_done": len(json.loads(r.steps_json or "[]")), "total_tokens": r.total_tokens,
        "created_by_name": r.created_by_name, "created_at": _iso(r.created_at), "finished_at": _iso(r.finished_at),
        "step_started_at": _iso(r.step_started_at), "chain_version": r.chain_version,
        "suggestion_count": db.query(func.count(AiSuggestion.id)).filter(AiSuggestion.run_id == r.id).scalar() or 0,
    }


def _suggestion_out(x: AiSuggestion) -> dict:
    return {"id": x.id, "parent_id": x.parent_id, "kind": x.kind, "position": x.position, "name": x.name,
            "value_kind": x.value_kind,
            "value_group": analysis_run.group_of(x) if x.kind == "value" else None, "source_quote": x.source_quote, "quote_start": x.quote_start,
            "quote_end": x.quote_end, "status": x.status, "edited": x.edited,
            "data": json.loads(x.data_json) if x.data_json else None, "problem": x.problem,
            "reviewed_by_name": x.reviewed_by_name, "reviewed_at": _iso(x.reviewed_at),
            "reject_reason": x.reject_reason, "reject_note": x.reject_note}


def _transfers(db: Session, r: AiRun, user: Optional[User]) -> list:
    """Projekte, in die Vorschlaege dieses Laufs (oder seiner Regel-Laeufe) uebernommen wurden."""
    runs = [r.id] + [x for (x,) in db.query(AiRun.id).filter(AiRun.source_run_id == r.id)]
    rows = (db.query(AiTrace.project_id, func.count(AiTrace.id), func.max(AiTrace.created_at))
            .filter(AiTrace.run_id.in_(runs)).group_by(AiTrace.project_id).all())
    out = []
    for pid, count, last in rows:
        project = db.get(models.Project, pid)
        if project is None or (user is not None and not can_read(db, pid, user)):
            continue
        out.append({"project_id": pid, "project_name": project.name, "elements": count, "last_at": _iso(last)})
    return sorted(out, key=lambda x: x["last_at"] or "", reverse=True)


def _chain_changed(db: Session, r: AiRun) -> Optional[bool]:
    """Ist die Kette seit dem Lauf geaendert worden? None bei Laeufen ohne gespeicherten Fingerabdruck."""
    if not r.chain_version:
        return None
    steps, is_default = ai_chain.load_chain(db, r.kind)
    return _fingerprint(db, steps, is_default, r.language, r.provider_id) != r.chain_version


def _fingerprint(db: Session, steps, is_default: bool, language: str, provider_id: Optional[int]) -> str:
    """Fingerabdruck der Kette inkl. der Temperatur, mit der jeder Schritt laeuft.

    Schritte ohne eigenen Anbieter laufen mit dem Anbieter des Laufs.
    """
    temps: List[Optional[float]] = []
    for s in steps:
        p = db.get(AiProvider, s.provider_id or provider_id) if (s.provider_id or provider_id) else None
        temps.append(p.temperature if p is not None else None)
    return ai_chain.chain_version(steps, is_default, language, temps)


def _run_full(db: Session, r: AiRun, user: Optional[User] = None) -> dict:
    out = _run_summary(db, r)
    sugg = (db.query(AiSuggestion).filter(AiSuggestion.run_id == r.id)
            .order_by(AiSuggestion.parent_id.is_(None).desc(), AiSuggestion.parent_id, AiSuggestion.position,
                      AiSuggestion.id).all())
    out.update({"input_text": r.input_text, "steps": json.loads(r.steps_json or "[]"),
                "questions": json.loads(r.questions_json or "[]"),
                "suggestions": [_suggestion_out(x) for x in sugg],
                "context": json.loads(r.context_json) if r.context_json else None,
                "chain_changed": _chain_changed(db, r)})
    if r.kind == "values":
        rule_runs = (db.query(AiRun).filter(AiRun.source_run_id == r.id).order_by(AiRun.id.desc()).all())
        out["rule_runs"] = [_run_summary(db, x) for x in rule_runs]
        out["accepted_categories"] = len(analysis_run.accepted_catalog(db, r))
        out["accepted_boundaries"] = analysis_run.accepted_boundaries(db, r)
        out["transfers"] = _transfers(db, r, user)
    return out


def _get_run(db: Session, analysis_id: int, run_id: int) -> AiRun:
    r = db.get(AiRun, run_id)
    if not r or r.analysis_id != analysis_id:
        raise _err(404, "run_not_found")
    return r


def _usable_provider(db: Session, user: User, provider_id: int, privacy_ack: bool) -> AiProvider:
    provider = db.get(AiProvider, provider_id)
    if provider is None:
        raise _err(404, "provider_not_found")
    if not provider.approved:
        raise _err(422, "provider_not_approved")
    if not ai_service.may_use(db, user, provider):
        raise _err(403, "provider_not_allowed")
    if provider.kind in prov.CLOUD_KINDS and not privacy_ack:
        raise _err(422, "privacy_ack_required")
    return provider


def _ensure_idle(db: Session, analysis_id: int) -> None:
    running = db.query(AiRun).filter(AiRun.analysis_id == analysis_id, AiRun.status == "running").all()
    if any(analysis_run.is_active(r.id) for r in running):
        raise _err(409, "run_already_running")


def _launch(db: Session, a: AiAnalysis, user: User, run: AiRun) -> dict:
    steps, is_default = ai_chain.load_chain(db, run.kind)
    run.step_count = len(steps)
    run.chain_version = _fingerprint(db, steps, is_default, run.language, run.provider_id)
    db.add(run)
    _touch(a)
    db.commit()
    db.refresh(run)
    analysis_run.start(run.id, user.id)
    db.refresh(run)
    return _run_summary(db, run)


@router.post("/{analysis_id}/runs", status_code=202)
def start_run(analysis_id: int, payload: RunIn, db: Session = Depends(get_db),
              user: User = Depends(require_writer)) -> dict:
    a = _get_analysis(db, analysis_id)
    ids = list(dict.fromkeys(payload.requirement_ids or ([payload.requirement_id] if payload.requirement_id else [])))
    if not ids:
        raise _err(422, "requirement_missing")
    reqs = [_get_req(db, analysis_id, i) for i in ids]
    reqs = _selection_roots(db, reqs)
    provider = _usable_provider(db, user, payload.provider_id, payload.privacy_ack)
    req = reqs[0]
    if len(reqs) == 1:
        text, title = effective_text(db, req), req.title
    else:
        # Jede Anforderung mit Ueberschrift, damit die KI die Teile auseinanderhaelt
        text = "\n\n".join(f"## {r.title}\n{effective_text(db, r)}".strip() for r in reqs if effective_text(db, r).strip())
        title = " + ".join(r.title for r in reqs)
        if len(title) > 300:
            title = title[:299] + "…"
    if not text.strip():
        raise _err(422, "requirement_empty")
    if len(text) > MAX_RUN_TEXT:
        raise _err(422, "requirement_too_long", str(MAX_RUN_TEXT))
    _ensure_idle(db, analysis_id)
    run = AiRun(analysis_id=analysis_id, requirement_id=req.id, requirement_title=title, input_text=text,
                provider_id=provider.id, provider_name=provider.name, model=provider.model, language=a.language,
                kind="values", status="running", created_by=user.id, created_by_name=user.username)
    return _launch(db, a, user, run)


@router.post("/{analysis_id}/runs/{run_id}/rules", status_code=202)
def start_rules_run(analysis_id: int, run_id: int, payload: RulesRunIn, db: Session = Depends(get_db),
                    user: User = Depends(require_writer)) -> dict:
    """Zweiter Schritt: Regeln, Constraints und Entscheidungstabelle auf Basis der angenommenen Werte."""
    a = _get_analysis(db, analysis_id)
    source = _get_run(db, analysis_id, run_id)
    analysis_run.mark_interrupted(db, source)
    if source.kind != "values" or source.status != "done":
        raise _err(409, "source_run_not_done")
    catalog = analysis_run.accepted_catalog(db, source)
    if not catalog:
        raise _err(422, "no_accepted_values")
    provider = _usable_provider(db, user, payload.provider_id, payload.privacy_ack)
    _ensure_idle(db, analysis_id)
    run = AiRun(analysis_id=analysis_id, requirement_id=source.requirement_id,
                requirement_title=source.requirement_title, input_text=source.input_text,
                provider_id=provider.id, provider_name=provider.name, model=provider.model, language=a.language,
                kind="rules", source_run_id=source.id, context_json=json.dumps(catalog, ensure_ascii=False),
                status="running", created_by=user.id, created_by_name=user.username)
    return _launch(db, a, user, run)


@router.get("/{analysis_id}/runs")
def list_runs(analysis_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list:
    _get_analysis(db, analysis_id)
    runs = db.query(AiRun).filter(AiRun.analysis_id == analysis_id).order_by(AiRun.id.desc()).all()
    return [_run_summary(db, r) for r in runs]


@router.get("/{analysis_id}/runs/{run_id}")
def get_run(analysis_id: int, run_id: int, db: Session = Depends(get_db),
            user: User = Depends(get_current_user)) -> dict:
    return _run_full(db, _get_run(db, analysis_id, run_id), user)


@router.delete("/{analysis_id}/runs/{run_id}", status_code=204)
def delete_run(analysis_id: int, run_id: int, db: Session = Depends(get_db),
               _: User = Depends(require_writer)) -> None:
    r = _get_run(db, analysis_id, run_id)
    analysis_run.mark_interrupted(db, r)
    if r.status == "running":
        raise _err(409, "run_already_running")
    # Regel-Laeufe bleiben erhalten (sie tragen ihre eigene Momentaufnahme der Werte)
    db.query(AiRun).filter(AiRun.source_run_id == r.id).update({AiRun.source_run_id: None})
    db.query(AiSuggestion).filter(AiSuggestion.run_id == r.id).delete(synchronize_session=False)
    db.delete(r)
    db.commit()


def _descendants(db: Session, x: AiSuggestion) -> List[AiSuggestion]:
    out: List[AiSuggestion] = []
    todo = [x.id]
    while todo:
        kids = db.query(AiSuggestion).filter(AiSuggestion.parent_id.in_(todo)).all()
        out.extend(kids)
        todo = [k.id for k in kids]
    return out


def _dt_categories(x: AiSuggestion) -> List[str]:
    """Ursachen und Wirkungen, die eine Regelzeile oder ein ET-Constraint verwendet."""
    data = json.loads(x.data_json or "{}")
    if x.kind == "dt_constraint":
        return list(data.get("targets") or []) + [n for n in (data.get("from"), data.get("to")) if n]
    return [k for part in ("causes", "effects") for k, v in (data.get(part) or {}).items() if v != "-"]


@router.put("/{analysis_id}/suggestions/{suggestion_id}")
def update_suggestion(analysis_id: int, suggestion_id: int, payload: SuggestionIn, db: Session = Depends(get_db),
                      user: User = Depends(require_writer)) -> dict:
    """Vorschlag pruefen.

    Kategorien/Werte: Ablehnen lehnt alle Werte und Unterklassen darunter mit ab; Annehmen nimmt die
    uebergeordneten Werte und die Kategorie mit an und die noch offenen Werte darunter. Entscheidungstabelle: Eine angenommene Regelzeile nimmt
    die Rollen ihrer Kategorien mit an; eine abgelehnte Rolle lehnt die Regelzeilen ab, die sie verwenden.
    """
    x = db.get(AiSuggestion, suggestion_id)
    run = db.get(AiRun, x.run_id) if x else None
    if not x or not run or run.analysis_id != analysis_id:
        raise _err(404, "suggestion_not_found")
    if payload.name is not None and payload.name != x.name and x.kind in ("category", "value", "constraint"):
        x.name, x.edited = payload.name, True
    if payload.value_kind is not None and x.kind == "value" and payload.value_kind != x.value_kind:
        x.value_kind, x.edited = payload.value_kind, True
    if payload.value_group is not None and x.kind == "value":
        parent = db.get(AiSuggestion, x.parent_id) if x.parent_id else None
        if parent is None or parent.kind != "category":
            raise _err(422, "group_not_allowed")        # Unterklassen folgen ihrem Wert
        if payload.value_group != analysis_run.group_of(x):
            x.value_group, x.edited = payload.value_group, True
            if x.value_kind == "boundary":
                x.value_kind = "valid"
            if payload.value_group == "boundary":       # Grenzwerte haben keine Unterklassen
                for d in _descendants(db, x):
                    db.delete(d)
    if payload.role is not None and x.kind == "dt_role":
        data = json.loads(x.data_json or "{}")
        if data.get("role") != payload.role:
            data["role"] = payload.role
            x.data_json, x.edited = json.dumps(data), True
    if payload.status is not None:
        _apply_status(db, run, x, payload.status, user.username)
    if payload.reject_reason is not None or payload.reject_note is not None:
        if x.status != "rejected":
            raise _err(422, "reason_requires_rejected")
        if payload.reject_reason is not None:
            x.reject_reason = payload.reject_reason or None
        if payload.reject_note is not None:
            x.reject_note = payload.reject_note or None
    db.commit()
    return _run_full(db, run, user)


def _set_status(x: AiSuggestion, status: str, reviewer: str) -> None:
    """Status mit Pruefnachweis setzen; "open" loescht Nachweis und Ablehnungsgrund."""
    if x.status == status:
        return
    x.status = status
    if status == "open":
        x.reviewed_by_name = x.reviewed_at = None
    else:
        x.reviewed_by_name, x.reviewed_at = reviewer, datetime.now(timezone.utc).replace(tzinfo=None)
    if status != "rejected":
        x.reject_reason = x.reject_note = None


def _is_quoted(x: AiSuggestion) -> bool:
    return x.quote_start is not None


def _apply_status(db: Session, run: AiRun, x: AiSuggestion, status: str, reviewer: str,
                  only_quoted: bool = False) -> None:
    """Status setzen und die Folgen fuer abhaengige Vorschlaege mitziehen (siehe update_suggestion).

    only_quoted: beim Annehmen nur belegte Vorschlaege darunter mitnehmen ("Nur belegte annehmen").
    """
    _set_status(x, status, reviewer)
    if status == "rejected":
        for d in _descendants(db, x):
            _set_status(d, "rejected", reviewer)
    if status == "accepted":
        for d in _descendants(db, x):       # Kategorie/Wert annehmen: offene Werte darunter mit annehmen
            if d.status == "open" and (not only_quoted or _is_quoted(d)):
                _set_status(d, "accepted", reviewer)
        parent = db.get(AiSuggestion, x.parent_id) if x.parent_id else None
        while parent is not None:
            _set_status(parent, "accepted", reviewer)
            parent = db.get(AiSuggestion, parent.parent_id) if parent.parent_id else None
    if x.kind in ("dt_rule", "dt_constraint") and status == "accepted":
        used = set(_dt_categories(x))
        for role in db.query(AiSuggestion).filter(AiSuggestion.run_id == run.id, AiSuggestion.kind == "dt_role"):
            if role.name in used:
                _set_status(role, "accepted", reviewer)
    if x.kind == "dt_role" and status == "rejected":
        for row in db.query(AiSuggestion).filter(AiSuggestion.run_id == run.id,
                                                 AiSuggestion.kind.in_(("dt_rule", "dt_constraint"))):
            if x.name in _dt_categories(row):
                _set_status(row, "rejected", reviewer)


class ReviewIn(BaseModel):
    status: Literal["open", "accepted", "rejected"]
    ids: Optional[List[int]] = Field(default=None, max_length=2000)    # nur diese Vorschlaege ...
    kinds: Optional[List[Literal["category", "value", "constraint", "dt_role", "dt_rule", "dt_constraint"]]] = None   # ... oder Arten
    only_open: bool = False                                            # nur noch offene aendern
    only_quoted: bool = False                                          # nur Vorschlaege mit Beleg im Text


@router.post("/{analysis_id}/runs/{run_id}/suggestions/review")
def review_suggestions(analysis_id: int, run_id: int, payload: ReviewIn, db: Session = Depends(get_db),
                       user: User = Depends(require_writer)) -> dict:
    """Mehrere Vorschlaege eines Laufs auf einmal pruefen (z. B. "Alle annehmen"), mit denselben Folgen wie einzeln."""
    run = _get_run(db, analysis_id, run_id)
    q = db.query(AiSuggestion).filter(AiSuggestion.run_id == run.id)
    if payload.ids is not None:
        q = q.filter(AiSuggestion.id.in_(payload.ids))
    if payload.kinds:
        q = q.filter(AiSuggestion.kind.in_(payload.kinds))
    if payload.only_open:
        q = q.filter(AiSuggestion.status == "open")
    if payload.only_quoted:
        q = q.filter(AiSuggestion.quote_start.isnot(None))
    rows = q.order_by(AiSuggestion.id).all()
    if payload.status == "open":
        for x in rows:
            _set_status(x, "open", user.username)
    else:
        for x in rows:
            _apply_status(db, run, x, payload.status, user.username, only_quoted=payload.only_quoted)
    db.commit()
    return _run_full(db, run, user)


# ---------------------------------------------------------------------------
# Uebernahme ins Projekt (Rueckverfolgbarkeit ueber AiTrace)
# ---------------------------------------------------------------------------

class TransferIn(BaseModel):
    project_id: Optional[int] = None                 # bestehendes Projekt ...
    new_project_name: Optional[str] = Field(default=None, max_length=200)   # ... oder neues
    rules_run_id: Optional[int] = None               # Regel-Lauf dieses Werte-Laufs (optional)
    include_constraints: bool = True
    include_decision_table: bool = True
    group: Literal["ec", "boundary", "dt"] = "ec"    # Aequivalenzklassen, Grenzwerte oder Entscheidungstabelle
    category_id: Optional[int] = None                # Grenzwerte: Kategorie (je Wertebereich ein Projekt)
    project_group: Optional[str] = Field(default=None, max_length=200)    # Projekt in diese Projektgruppe
    dry_run: bool = False                            # nur Vorschau, nichts wird gespeichert

    @field_validator("project_group")
    @classmethod
    def _group_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = reject_control_chars(v).strip()
        return v or None

    @field_validator("new_project_name")
    @classmethod
    def _new_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = reject_control_chars(v).strip()
        return v or None


@router.post("/{analysis_id}/runs/{run_id}/transfer")
def transfer_run(analysis_id: int, run_id: int, payload: TransferIn, db: Session = Depends(get_db),
                 user: User = Depends(require_writer)) -> dict:
    """Angenommene Vorschlaege eines Werte-Laufs (wahlweise mit einem Regel-Lauf) in ein Projekt uebernehmen."""
    a = _get_analysis(db, analysis_id)
    run = _get_run(db, analysis_id, run_id)
    analysis_run.mark_interrupted(db, run)
    if run.kind != "values" or run.status != "done":
        raise _err(409, "source_run_not_done")
    if payload.group == "dt":
        if payload.rules_run_id is None:
            raise _err(422, "rules_run_invalid")
    elif payload.group == "boundary":
        cat = db.get(AiSuggestion, payload.category_id) if payload.category_id else None
        if cat is None or cat.run_id != run.id or cat.kind != "category":
            raise _err(422, "category_required")
        if not analysis_run.accepted_boundaries(db, run, category_id=cat.id):
            raise _err(422, "no_accepted_boundaries")
    elif not analysis_run.accepted_catalog(db, run):
        raise _err(422, "no_accepted_values")
    rules_run = None
    if payload.rules_run_id is not None and payload.group in ("ec", "dt"):
        rules_run = db.get(AiRun, payload.rules_run_id)
        if (rules_run is None or rules_run.analysis_id != analysis_id or rules_run.kind != "rules"
                or rules_run.source_run_id != run.id or rules_run.status != "done"):
            raise _err(422, "rules_run_invalid")
    if payload.group == "dt" and not ai_transfer.has_decision_table(db, rules_run):
        raise _err(422, "no_accepted_decision_table")
    if (payload.project_id is None) == (payload.new_project_name is None):
        raise _err(422, "target_required")
    if payload.project_id is not None:
        project = db.get(models.Project, payload.project_id)
        if project is None or not can_read(db, project.id, user):
            raise _err(404, "project_not_found")       # fremde Projekte nicht preisgeben
        if not can_write(db, project.id, user):
            raise _err(403, "project_forbidden")
        if project.archived_at is not None:
            raise _err(409, "project_archived")
    else:
        if find_project_by_name(db, payload.new_project_name):
            raise _err(409, "project_exists", payload.new_project_name)
        project = models.Project(name=payload.new_project_name)
        db.add(project)
        db.flush()
        grant(db, project.id, user.id, "editor")
    if payload.project_group:
        from .api_project_groups import get_or_create_group
        project.group_id = get_or_create_group(db, payload.project_group, user.id).id
    return ai_transfer.transfer(db, user, a, run, project, rules_run, payload.include_constraints,
                                payload.include_decision_table, payload.dry_run, group=payload.group,
                                category_id=payload.category_id if payload.group == "boundary" else None)
