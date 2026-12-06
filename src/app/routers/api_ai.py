"""KI-Anbindung in den Einstellungen.

Admin (nur in der Oberflaeche, nicht per API-Token):
- GET    /api/ai/providers               Alle Anbieter mit Freigaben (ohne Keys)
- POST   /api/ai/providers               Anbieter anlegen
- PUT    /api/ai/providers/{id}          Anbieter aendern (Key leer = unveraendert)
- DELETE /api/ai/providers/{id}          Anbieter loeschen
- POST   /api/ai/providers/{id}/test     Verbindung testen
- GET    /api/ai/settings                Kostenlimits und Verbrauch im laufenden Monat
- PUT    /api/ai/settings                Kostenlimits setzen
- GET    /api/ai/log                     Aufrufprotokoll (ohne Inhalte)

Alle angemeldeten Benutzer:
- GET    /api/ai/available               Anbieter, die der Benutzer nutzen darf
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from .. import secret_store
from ..ai import providers as prov
from ..ai import service
from ..auth_deps import get_current_user, require_admin
from ..database import get_db
from ..models.ai import AiCallLog, AiProvider, AiProviderUser
from ..models.auth import User
from ..name_validation import reject_control_chars

router = APIRouter(prefix="/api/ai", tags=["ai"])


class ProviderIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    kind: str
    model: str = Field(min_length=1, max_length=200)
    base_url: Optional[str] = Field(default=None, max_length=500)
    api_version: Optional[str] = Field(default=None, max_length=50)
    api_key: Optional[str] = Field(default=None, max_length=2000)   # leer = unveraendert (bei PUT)
    clear_key: bool = False
    approved: bool = False
    available_to_all: bool = True
    user_ids: List[int] = []

    @field_validator("name", "model")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("darf nicht leer sein")
        reject_control_chars(v)
        return v

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        if v not in prov.KINDS:
            raise ValueError(f"unbekannter Anbieter, erlaubt: {', '.join(prov.KINDS)}")
        return v

    @field_validator("base_url", "api_version", "api_key")
    @classmethod
    def _blank_none(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() or None if v is not None else None


class LimitsIn(BaseModel):
    per_analysis: int = Field(ge=0, le=100_000_000)
    per_month: int = Field(ge=0, le=10_000_000_000)


def _out(db: Session, p: AiProvider) -> dict:
    return {
        "id": p.id, "name": p.name, "kind": p.kind, "model": p.model, "base_url": p.base_url,
        "api_version": p.api_version, "has_key": bool(p.api_key_enc), "key_hint": p.key_hint,
        "approved": p.approved, "available_to_all": p.available_to_all,
        "user_ids": service.allowed_user_ids(db, p.id), "cloud": p.kind in prov.CLOUD_KINDS,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


def _check_config(payload: ProviderIn, has_key: bool) -> None:
    """Pflichtangaben je Anbieter (URL, Key) pruefen, bevor gespeichert wird."""
    cfg = prov.ProviderConfig(kind=payload.kind, model=payload.model, base_url=payload.base_url,
                              api_version=payload.api_version, api_key="x" if has_key else None)
    try:
        prov.validate_config(cfg)
    except prov.AiError as exc:
        raise HTTPException(status_code=422, detail={"code": "ai_config_invalid", "detail": exc.detail})


def _apply(db: Session, p: AiProvider, payload: ProviderIn) -> None:
    clash = db.query(AiProvider).filter(AiProvider.name == payload.name, AiProvider.id != (p.id or 0)).first()
    if clash:
        raise HTTPException(status_code=409, detail="Ein KI-Anbieter mit diesem Namen existiert bereits")
    if payload.clear_key:
        p.api_key_enc, p.key_hint = None, None
    elif payload.api_key:
        p.api_key_enc, p.key_hint = secret_store.encrypt(payload.api_key), secret_store.hint(payload.api_key)
    _check_config(payload, bool(p.api_key_enc))
    p.name, p.kind, p.model = payload.name, payload.kind, payload.model
    p.base_url, p.api_version = payload.base_url, payload.api_version
    p.approved, p.available_to_all = payload.approved, payload.available_to_all
    if p.id is None:
        db.add(p)
        db.flush()
    valid_ids = {u.id for u in db.query(User).filter(User.id.in_(payload.user_ids))} if payload.user_ids else set()
    db.query(AiProviderUser).filter(AiProviderUser.provider_id == p.id).delete()
    for uid in sorted(valid_ids):
        db.add(AiProviderUser(provider_id=p.id, user_id=uid))
    db.commit()
    db.refresh(p)


def _get(db: Session, pid: int) -> AiProvider:
    p = db.get(AiProvider, pid)
    if not p:
        raise HTTPException(status_code=404, detail="KI-Anbieter nicht gefunden")
    return p


@router.get("/providers")
def list_providers(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list:
    return [_out(db, p) for p in db.query(AiProvider).order_by(AiProvider.name)]


@router.post("/providers", status_code=201)
def create_provider(payload: ProviderIn, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    p = AiProvider()
    _apply(db, p, payload)
    return _out(db, p)


@router.put("/providers/{provider_id}")
def update_provider(provider_id: int, payload: ProviderIn, db: Session = Depends(get_db),
                    _: User = Depends(require_admin)) -> dict:
    p = _get(db, provider_id)
    _apply(db, p, payload)
    return _out(db, p)


@router.delete("/providers/{provider_id}", status_code=204)
def delete_provider(provider_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    p = _get(db, provider_id)
    db.query(AiProviderUser).filter(AiProviderUser.provider_id == provider_id).delete()
    db.delete(p)
    db.commit()


@router.post("/providers/{provider_id}/test")
def test_provider(provider_id: int, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> dict:
    p = _get(db, provider_id)
    try:
        result = service.test_connection(db, user, p)
    except service.AiAccessError as exc:
        return {"ok": False, "code": exc.code}
    except prov.AiError as exc:
        return {"ok": False, "code": exc.code}
    return {"ok": True, "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
            "reply": result.text.strip()[:100]}


@router.get("/settings")
def get_settings(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    return {"limits": service.get_limits(db), "month_usage": service.month_usage(db)}


@router.put("/settings")
def put_settings(payload: LimitsIn, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    service.set_limits(db, payload.per_analysis, payload.per_month)
    return {"limits": service.get_limits(db), "month_usage": service.month_usage(db)}


@router.get("/log")
def get_log(limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db),
            _: User = Depends(require_admin)) -> list:
    rows = db.query(AiCallLog).order_by(AiCallLog.id.desc()).limit(limit)
    return [{
        "id": r.id, "created_at": r.created_at.isoformat() if isinstance(r.created_at, datetime) else r.created_at,
        "username": r.username, "provider_name": r.provider_name, "model": r.model, "purpose": r.purpose,
        "input_tokens": r.input_tokens, "output_tokens": r.output_tokens, "success": r.success,
        "error_code": r.error_code, "duration_ms": r.duration_ms,
    } for r in rows]


@router.get("/available")
def available(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list:
    """Anbieter, die der angemeldete Benutzer fuer Analysen nutzen darf (ohne Key-Angaben)."""
    return [{"id": p.id, "name": p.name, "kind": p.kind, "model": p.model, "cloud": p.kind in prov.CLOUD_KINDS}
            for p in service.usable_providers(db, user)]
