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
- GET    /api/ai/chain                   Agenten-Kette mit Prompts DE/EN (gespeichert oder Standard)
- PUT    /api/ai/chain                   Agenten-Kette speichern
- DELETE /api/ai/chain                   Standard-Kette wiederherstellen
- GET    /api/ai/chain/defaults          Standard-Prompts je Rolle
- POST   /api/ai/chain/trial             Probelauf der Kette mit einem Beispieltext

Alle angemeldeten Benutzer:
- GET    /api/ai/available               Anbieter, die der Benutzer nutzen darf
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from .. import secret_store
from ..ai import providers as prov
from ..ai import chain as ai_chain
from ..review import criteria as review_criteria
from ..review import splitting as review_splitting
from ..ai import prompts as ai_prompts
from ..ai import service
from ..auth_deps import get_current_user, require_admin
from ..database import get_db
from ..models.ai import AiAgentStep, AiCallLog, AiProvider, AiProviderUser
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
    # Temperatur; null = Standard des Anbieters (nichts mitschicken). Obergrenze je Anbieter in validate_config
    temperature: Optional[float] = Field(default=prov.DEFAULT_TEMPERATURE, ge=0, le=2)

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
        "approved": p.approved, "available_to_all": p.available_to_all, "temperature": p.temperature,
        "user_ids": service.allowed_user_ids(db, p.id), "cloud": p.kind in prov.CLOUD_KINDS,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


def _check_config(payload: ProviderIn, has_key: bool) -> None:
    """Pflichtangaben je Anbieter (URL, Key) pruefen, bevor gespeichert wird."""
    cfg = prov.ProviderConfig(kind=payload.kind, model=payload.model, base_url=payload.base_url,
                              api_version=payload.api_version, api_key="x" if has_key else None,
                              temperature=payload.temperature)
    try:
        prov.validate_config(cfg)
    except prov.AiError as exc:
        raise HTTPException(status_code=422, detail={"code": "ai_config_invalid", "detail": exc.detail}) from exc


def _apply(db: Session, p: AiProvider, payload: ProviderIn) -> None:
    clash = db.query(AiProvider).filter(AiProvider.name == payload.name, AiProvider.id != (p.id or 0)).first()
    if clash:
        raise HTTPException(status_code=409, detail="Ein KI-Anbieter mit diesem Namen existiert bereits")
    url_changed = p.id is not None and (payload.base_url != p.base_url or payload.kind != p.kind)
    if url_changed and p.api_key_enc and not payload.api_key and not payload.clear_key:
        # Gespeicherten Key nicht ungefragt an ein neues Ziel schicken
        raise HTTPException(status_code=422, detail={
            "code": "ai_key_required",
            "detail": "Nach einer Aenderung von URL oder Anbieter bitte den API-Key erneut eingeben"})
    if payload.clear_key:
        p.api_key_enc, p.key_hint = None, None
    elif payload.api_key:
        p.api_key_enc, p.key_hint = secret_store.encrypt(payload.api_key), secret_store.hint(payload.api_key)
    _check_config(payload, bool(p.api_key_enc))
    p.name, p.kind, p.model = payload.name, payload.kind, payload.model
    p.base_url, p.api_version = payload.base_url, payload.api_version
    p.approved, p.available_to_all = payload.approved, payload.available_to_all
    p.temperature = None if payload.temperature is None else round(payload.temperature, 2)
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
    # Schritte der Agenten-Kette mit diesem Anbieter nutzen danach den beim Start gewaehlten
    db.query(AiAgentStep).filter(AiAgentStep.provider_id == provider_id).update({AiAgentStep.provider_id: None})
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


# ---------------------------------------------------------------------------
# Agenten-Kette und Prompts (Admin)
# ---------------------------------------------------------------------------

class StepIn(BaseModel):
    name: str = Field(default="", max_length=100)
    role: str
    provider_id: Optional[int] = None
    max_tokens: int = Field(default=4096, ge=256, le=32000)
    prompt_de: str = Field(max_length=ai_prompts.MAX_PROMPT_CHARS)
    prompt_en: str = Field(max_length=ai_prompts.MAX_PROMPT_CHARS)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = v.strip()
        if v:
            reject_control_chars(v)
        return v


class ChainIn(BaseModel):
    steps: List[StepIn] = Field(max_length=ai_prompts.MAX_STEPS)


ChainName = Literal["values", "rules", "review", "split"]


class TrialIn(BaseModel):
    provider_id: int
    text: str = Field(min_length=1, max_length=20000)
    language: Literal["de", "en"] = "de"
    chain: ChainName = "values"
    categories: str = Field(default="", max_length=20000)   # fuer {kategorien} (Regel-Kette)
    item_type: Optional[Literal["requirement", "user_story"]] = None   # Review-Kette; leer = erkennen
    steps: Optional[List[StepIn]] = Field(default=None, max_length=ai_prompts.MAX_STEPS)  # ungespeicherter Entwurf


def _specs(db: Session, steps: List[StepIn], chain: str = "values") -> List[ai_prompts.StepSpec]:
    specs = [ai_prompts.StepSpec(role=s.role, prompt_de=s.prompt_de, prompt_en=s.prompt_en, name=s.name,
                                 provider_id=s.provider_id, max_tokens=s.max_tokens) for s in steps]
    try:
        ai_prompts.validate_chain(specs, chain)
    except ai_prompts.ChainInvalid as exc:
        raise HTTPException(status_code=422, detail={"code": "ai_chain_invalid", "reason": exc.reason,
                                                     "detail": exc.detail, "step": exc.step}) from exc
    for i, s in enumerate(specs):
        if s.provider_id is not None and db.get(AiProvider, s.provider_id) is None:
            raise HTTPException(status_code=422, detail={"code": "ai_chain_invalid", "reason": "unknown_provider",
                                                         "detail": str(s.provider_id), "step": i})
    return specs


def _chain_out(db: Session, chain: str) -> dict:
    steps, is_default = ai_chain.load_chain(db, chain)
    return {
        "chain": chain,
        "steps": [{"name": s.name, "role": s.role, "provider_id": s.provider_id, "max_tokens": s.max_tokens,
                   "prompt_de": s.prompt_de, "prompt_en": s.prompt_en} for s in steps],
        "is_default": is_default,
        "placeholders": list(ai_prompts.PLACEHOLDERS),
        "max_steps": ai_prompts.MAX_STEPS,
    }


@router.get("/chain")
def get_chain(chain: ChainName = Query("values"), db: Session = Depends(get_db),
              _: User = Depends(require_admin)) -> dict:
    return _chain_out(db, chain)


@router.put("/chain")
def put_chain(payload: ChainIn, chain: ChainName = Query("values"), db: Session = Depends(get_db),
              _: User = Depends(require_admin)) -> dict:
    ai_chain.save_chain(db, _specs(db, payload.steps, chain), chain)
    return _chain_out(db, chain)


@router.delete("/chain")
def reset_chain(chain: ChainName = Query("values"), db: Session = Depends(get_db),
                _: User = Depends(require_admin)) -> dict:
    ai_chain.reset_chain(db, chain)
    return _chain_out(db, chain)


@router.get("/chain/defaults")
def chain_defaults(chain: ChainName = Query("values"), _: User = Depends(require_admin)) -> dict:
    return {role: {"prompt_de": p["de"], "prompt_en": p["en"], "max_tokens": ai_prompts.DEFAULT_MAX_TOKENS[role]}
            for role, p in ai_prompts.prompts_for(chain).items()}


@router.post("/chain/trial")
def chain_trial(payload: TrialIn, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> dict:
    """Probelauf: fuehrt die (gespeicherte oder uebergebene) Kette mit einem Beispieltext aus.

    Nichts wird gespeichert ausser dem Aufrufprotokoll (ohne Inhalte)."""
    p = _get(db, payload.provider_id)
    specs = _specs(db, payload.steps, payload.chain) if payload.steps is not None else None
    extra = None
    if payload.chain == "review":
        extra = review_criteria.placeholders(db, payload.text, payload.item_type, payload.language)
    elif payload.chain == "split":
        extra = review_splitting.placeholders([], payload.language)
    run = ai_chain.run_chain(db, user, p, payload.text, payload.language, steps=specs, purpose="chain_trial",
                             chain=payload.chain, categories=payload.categories, extra=extra)
    return {
        "ok": run.error is None,
        "code": run.error,
        "failed_step": run.failed_step,
        "steps": [{"index": s.index, "role": s.role, "name": s.name, "provider_name": s.provider_name,
                   "model": s.model, "output": s.output, "input_tokens": s.input_tokens,
                   "output_tokens": s.output_tokens} for s in run.steps],
        "result": run.result,
        "total_tokens": run.total_tokens,
    }
