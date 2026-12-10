"""KI-Dienst: Rechte, Datenschutz-Freigabe, Kostenlimits und Protokoll rund um jeden KI-Aufruf.

Alle KI-Aufrufe der Anwendung laufen ueber ``call``. Es prueft
- ob der Anbieter vom Admin freigegeben ist (Datenschutz),
- ob der Benutzer den Anbieter nutzen darf (global oder ausdruecklich zugewiesen),
- die Token-Grenzen je Monat und je Analyse,
und protokolliert den Aufruf ohne Inhalte.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import secret_store
from ..models import AppState
from ..models.ai import AiCallLog, AiProvider, AiProviderUser
from ..models.auth import User
from .providers import AiError, AiResult, Message, ProviderConfig, complete

LIMIT_KEYS = {"per_analysis": "ai_limit_tokens_per_analysis", "per_month": "ai_limit_tokens_per_month"}


class AiAccessError(Exception):
    """Aufruf nicht erlaubt; ``code``: provider_not_approved, provider_not_allowed,
    monthly_limit_reached, analysis_limit_reached, key_unreadable."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


# ---------------------------------------------------------------------------
# Einstellungen (Kostenlimits)
# ---------------------------------------------------------------------------

def get_limits(db: Session) -> dict:
    out = {}
    for name, key in LIMIT_KEYS.items():
        row = db.get(AppState, key)
        try:
            out[name] = max(0, int(row.value)) if row else 0
        except ValueError:
            out[name] = 0
    return out


def set_limits(db: Session, per_analysis: int, per_month: int) -> dict:
    for name, value in (("per_analysis", per_analysis), ("per_month", per_month)):
        key = LIMIT_KEYS[name]
        row = db.get(AppState, key)
        if row is None:
            db.add(AppState(key=key, value=str(int(value))))
        else:
            row.value = str(int(value))
    db.commit()
    return get_limits(db)


def _month_start(now: Optional[datetime] = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return datetime(now.year, now.month, 1)


def month_usage(db: Session) -> dict:
    row = (db.query(func.coalesce(func.sum(AiCallLog.input_tokens), 0),
                    func.coalesce(func.sum(AiCallLog.output_tokens), 0),
                    func.count(AiCallLog.id))
           .filter(AiCallLog.created_at >= _month_start()).one())
    return {"input_tokens": int(row[0]), "output_tokens": int(row[1]),
            "total_tokens": int(row[0]) + int(row[1]), "calls": int(row[2])}


# ---------------------------------------------------------------------------
# Rechte
# ---------------------------------------------------------------------------

def allowed_user_ids(db: Session, provider_id: int) -> List[int]:
    return [r.user_id for r in db.query(AiProviderUser).filter(AiProviderUser.provider_id == provider_id)]


def may_use(db: Session, user: User, provider: AiProvider) -> bool:
    if user.role == "admin" or provider.available_to_all:
        return True
    return db.get(AiProviderUser, (provider.id, user.id)) is not None


def usable_providers(db: Session, user: User) -> List[AiProvider]:
    """Freigegebene Anbieter, die der Benutzer nutzen darf."""
    return [p for p in db.query(AiProvider).filter(AiProvider.approved == True).order_by(AiProvider.name)  # noqa: E712
            if may_use(db, user, p)]


def provider_config(provider: AiProvider) -> ProviderConfig:
    try:
        key = secret_store.decrypt(provider.api_key_enc)
    except secret_store.SecretUnavailable as exc:
        raise AiAccessError("key_unreadable") from exc
    return ProviderConfig(kind=provider.kind, model=provider.model, api_key=key,
                          base_url=provider.base_url, api_version=provider.api_version,
                          temperature=provider.temperature)


# ---------------------------------------------------------------------------
# Aufruf
# ---------------------------------------------------------------------------

def _log(db: Session, user: Optional[User], provider: AiProvider, purpose: str, result: Optional[AiResult],
         error: Optional[str], started: float) -> None:
    db.add(AiCallLog(
        user_id=user.id if user else None, username=user.username if user else None,
        provider_id=provider.id, provider_name=provider.name, model=provider.model, purpose=purpose,
        input_tokens=result.input_tokens if result else 0, output_tokens=result.output_tokens if result else 0,
        success=result is not None, error_code=error,
        duration_ms=int((time.monotonic() - started) * 1000),
    ))
    db.commit()


def check_budget(db: Session, analysis_tokens_used: int = 0) -> None:
    limits = get_limits(db)
    if limits["per_month"] and month_usage(db)["total_tokens"] >= limits["per_month"]:
        raise AiAccessError("monthly_limit_reached")
    if limits["per_analysis"] and analysis_tokens_used >= limits["per_analysis"]:
        raise AiAccessError("analysis_limit_reached")


def call(db: Session, user: User, provider: AiProvider, messages: List[Message], system: str = "",
         purpose: str = "analysis", max_tokens: int = 4096, json_mode: bool = False,
         analysis_tokens_used: int = 0) -> AiResult:
    """KI-Aufruf mit Freigabe-, Rechte- und Limitpruefung; jeder Aufruf wird protokolliert."""
    if not provider.approved:
        raise AiAccessError("provider_not_approved")
    if not may_use(db, user, provider):
        raise AiAccessError("provider_not_allowed")
    check_budget(db, analysis_tokens_used)
    return _execute(db, user, provider, messages, system, purpose, max_tokens, json_mode)


def test_connection(db: Session, user: User, provider: AiProvider) -> AiResult:
    """Kurzer Verbindungstest (auch vor der Freigabe; es werden keine Anforderungstexte gesendet)."""
    return _execute(db, user, provider, [Message("user", "Reply with OK.")], "", "connection_test", 16, False)


def _execute(db: Session, user: User, provider: AiProvider, messages: List[Message], system: str,
             purpose: str, max_tokens: int, json_mode: bool) -> AiResult:
    cfg = provider_config(provider)
    started = time.monotonic()
    try:
        result = complete(cfg, messages, system=system, max_tokens=max_tokens, json_mode=json_mode)
    except AiError as exc:
        _log(db, user, provider, purpose, None, exc.code, started)
        raise
    _log(db, user, provider, purpose, result, None, started)
    return result
