"""KI-Review ausfuehren: Kette ``review`` je Anforderung im Hintergrund, Ergebnis als pruefbare Befunde.

- Beim Start entsteht je Anforderung ein Lauf mit Status ``queued``. Ein Thread mit eigener
  Datenbank-Sitzung arbeitet sie nacheinander ab; nach jedem Schritt wird der Dialog gespeichert.
- Ergebnis: Bewertung 1..5 je Kriterium, Befunde (Kriterium, Schweregrad, Zitat, Problem, Vorschlag)
  und optionale Vorschlaege fuer neue Listeneintraege. Die Fundstelle jedes Zitats wird im
  geprueften Text gesucht; fehlt sie, ist das ein Hinweis auf eine erfundene Angabe.
- Laeuft ein Lauf nach einem Neustart nicht mehr (Thread weg), gilt er als abgebrochen (``interrupted``).
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from typing import Any, Callable, List, Set

from sqlalchemy.orm import Session

from ..ai import chain as ai_chain
from ..ai.analysis_run import locate
from ..ai.prompts import ChainInvalid
from ..database import SessionLocal
from ..models.ai import AiProvider
from ..models.auth import User
from ..models.review import ReviewFinding, ReviewRun
from . import criteria

MAX_FINDINGS = 50
MAX_LIST_SUGGESTIONS = 20
TEXT_MAX = 2000

_active: Set[int] = set()
_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _s(v: Any, limit: int = TEXT_MAX) -> str:
    if v is None or isinstance(v, (dict, list)):
        return ""
    return " ".join(str(v).split())[:limit]


def _rating(v: Any) -> int | None:
    try:
        n = round(float(v))
    except (TypeError, ValueError):
        return None
    return min(5, max(1, n))


def store_result(db: Session, run: ReviewRun, result: Any) -> int:
    """Bewertung, Befunde und Listen-Vorschlaege aus dem JSON des Zusammenfuehrers speichern."""
    data = result if isinstance(result, dict) else {}
    allowed = criteria.criteria_for(run.item_type)
    raw = data.get("ratings") if isinstance(data.get("ratings"), dict) else {}
    ratings = {}
    for key, value in raw.items():
        k = str(key).strip().lower()
        r = _rating(value)
        if k in allowed and r is not None:
            ratings[k] = r
    run.ratings_json = json.dumps(ratings)
    run.summary = _s(data.get("summary")) or None

    suggestions = []
    for x in data.get("list_suggestions") or []:
        if not isinstance(x, dict):
            continue
        kind = _s(x.get("list"), 10).lower()
        term = _s(x.get("term"), 300)
        if kind in ("badword", "check") and term:
            suggestions.append({"list": kind, "term": term, "hint": _s(x.get("hint"), 500)})
        if len(suggestions) >= MAX_LIST_SUGGESTIONS:
            break
    run.list_suggestions_json = json.dumps(suggestions, ensure_ascii=False)

    count = 0
    for x in data.get("findings") or []:
        if not isinstance(x, dict):
            continue
        issue = _s(x.get("issue"))
        if not issue:
            continue
        severity = _s(x.get("severity"), 10).lower()
        quote = _s(x.get("quote")) or None
        span = locate(run.input_text, quote) if quote else None
        db.add(ReviewFinding(run_id=run.id, position=count, criterion=criteria.normalize_criterion(x.get("criterion")),
                             severity=severity if severity in criteria.SEVERITIES else "medium",
                             issue=issue, suggestion=_s(x.get("suggestion")) or None, source_quote=quote,
                             quote_start=span[0] if span else None, quote_end=span[1] if span else None))
        count += 1
        if count >= MAX_FINDINGS:
            break
    return count


def _execute_one(db: Session, run: ReviewRun, user: User) -> None:
    provider = db.get(AiProvider, run.provider_id) if run.provider_id else None
    if provider is None:
        run.status, run.error_code, run.finished_at = "failed", "provider_not_allowed", _now()
        db.commit()
        return
    run.status, run.started_at = "running", _now()
    db.commit()
    steps: List[dict] = []

    def on_step(sr: ai_chain.StepResult) -> None:
        steps.append({"index": sr.index, "role": sr.role, "name": sr.name, "provider_name": sr.provider_name,
                      "model": sr.model, "output": sr.output, "input_tokens": sr.input_tokens,
                      "output_tokens": sr.output_tokens, "truncated": sr.truncated, "seconds": sr.seconds,
                      "prompt_hash": sr.prompt_hash, "max_tokens": sr.max_tokens})
        run.steps_json = json.dumps(steps, ensure_ascii=False)
        run.step_started_at = None
        run.total_tokens = sum(s["input_tokens"] + s["output_tokens"] for s in steps)
        db.commit()

    def on_start(index: int, name: str) -> None:
        run.step_started_at = _now()
        db.commit()

    extra = criteria.placeholders(db, run.input_text, run.item_type, run.language)
    try:
        result = ai_chain.run_chain(db, user, provider, run.input_text, run.language, purpose="review",
                                    on_step=on_step, on_start=on_start, chain="review", extra=extra)
    except ChainInvalid:
        run.status, run.error_code, run.finished_at = "failed", "chain_invalid", _now()
        db.commit()
        return
    run.total_tokens = result.total_tokens
    if result.error:
        run.status, run.error_code, run.failed_step = "failed", result.error, result.failed_step
    else:
        store_result(db, run, result.result)
        run.status = "done"
    run.finished_at = _now()
    db.commit()


def _execute(run_ids: List[int], user_id: int) -> None:
    db = SessionLocal()
    try:
        for run_id in run_ids:
            try:
                run = db.get(ReviewRun, run_id)
                if run is None or run.status != "queued":
                    continue
                user = db.get(User, user_id)
                if user is None:
                    run.status, run.error_code, run.finished_at = "failed", "provider_not_allowed", _now()
                    db.commit()
                    continue
                _execute_one(db, run, user)
            except Exception:  # unerwarteter Fehler: Lauf nicht haengen lassen, mit dem naechsten weitermachen
                db.rollback()
                run = db.get(ReviewRun, run_id)
                if run is not None and run.status in ("queued", "running"):
                    run.status, run.error_code, run.finished_at = "failed", "internal_error", _now()
                    db.commit()
            finally:
                with _lock:
                    _active.discard(run_id)
    finally:
        with _lock:
            _active.difference_update(run_ids)
        db.close()


def _thread_spawn(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, name="ai-review-run", daemon=True).start()


# Fuer Tests ersetzbar (z. B. sofort im selben Thread ausfuehren)
spawn: Callable[[Callable[[], None]], None] = _thread_spawn


def start(run_ids: List[int], user_id: int) -> None:
    with _lock:
        _active.update(run_ids)
    ids = list(run_ids)
    spawn(lambda: _execute(ids, user_id))


def is_active(run_id: int) -> bool:
    with _lock:
        return run_id in _active


def mark_interrupted(db: Session, run: ReviewRun) -> None:
    """Lauf wartet oder laeuft, aber kein Thread arbeitet mehr daran (z. B. nach Neustart)."""
    if run.status in ("queued", "running") and not is_active(run.id):
        run.status, run.error_code, run.finished_at = "failed", "interrupted", _now()
        db.commit()
