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
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..ai import importer
from ..auth_deps import get_current_user, require_writer
from ..database import get_db
from ..models.ai import AiAnalysis, AiRequirement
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
