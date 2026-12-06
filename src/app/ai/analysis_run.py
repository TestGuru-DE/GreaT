"""KI-Analyselauf: Agenten-Kette im Hintergrund ausfuehren und das Ergebnis als pruefbare Vorschlaege speichern.

- Der Lauf startet sofort mit Status ``running``; die Kette laeuft in einem eigenen Thread mit eigener
  Datenbank-Sitzung. Nach jedem Schritt wird der Dialog gespeichert (Fortschritt in der Oberflaeche).
- Ergebnis: je Kategorie und je Wert ein Vorschlag (``AiSuggestion``) mit Belegstelle. Die Fundstelle des
  Zitats im analysierten Text wird gesucht; fehlt sie, ist das ein Hinweis auf eine erfundene Angabe.
- Laeuft ein Lauf nach einem Neustart nicht mehr (Thread weg), gilt er als abgebrochen (``interrupted``).
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models.ai import AiProvider, AiRun, AiSuggestion
from ..models.auth import User
from . import chain as ai_chain
from .prompts import ChainInvalid

VALUE_KINDS = ("valid", "invalid", "boundary")
NAME_MAX = 300
MAX_CATEGORIES = 100
MAX_VALUES = 100

_active: Set[int] = set()
_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Belegstellen
# ---------------------------------------------------------------------------

def locate(text: str, quote: Optional[str]) -> Optional[Tuple[int, int]]:
    """Fundstelle eines Zitats im Text: genau, ohne Gross/Klein, dann mit beliebigem Leerraum."""
    if not quote or not text:
        return None
    q = quote.strip().strip('"„“”\'').strip()
    if len(q) < 2:
        return None
    i = text.find(q)
    if i >= 0:
        return i, i + len(q)
    i = text.lower().find(q.lower())
    if i >= 0:
        return i, i + len(q)
    words = q.split()
    if not words:
        return None
    m = re.search(r"\s+".join(re.escape(w) for w in words), text, re.IGNORECASE)
    return (m.start(), m.end()) if m else None


# ---------------------------------------------------------------------------
# Ergebnis -> Vorschlaege
# ---------------------------------------------------------------------------

def _s(v: Any, limit: int = NAME_MAX) -> str:
    if v is None:
        return ""
    if not isinstance(v, str):
        v = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
    v = " ".join(v.split())
    return v[:limit]


def _kind(v: Any) -> str:
    k = _s(v, 30).lower()
    aliases = {"gültig": "valid", "gueltig": "valid", "ungültig": "invalid", "ungueltig": "invalid",
               "error": "invalid", "fehler": "invalid", "grenzwert": "boundary", "boundary value": "boundary"}
    k = aliases.get(k, k)
    return k if k in VALUE_KINDS else "valid"


def store_result(db: Session, run: AiRun, result: Any) -> int:
    """Kategorien/Werte aus dem JSON der KI als Vorschlaege anlegen; liefert die Zahl der Vorschlaege."""
    cats = result.get("categories") if isinstance(result, dict) else None
    questions = result.get("questions") if isinstance(result, dict) else None
    run.questions_json = json.dumps([_s(q, 1000) for q in (questions or []) if _s(q)][:50], ensure_ascii=False)
    count = 0
    seen_cats: Dict[str, AiSuggestion] = {}
    seen_values: Dict[int, List[str]] = {}   # je Kategorie, in Reihenfolge
    for c in (cats or [])[:MAX_CATEGORIES]:
        if not isinstance(c, dict):
            continue
        name = _s(c.get("name"))
        if not name:
            continue
        key = name.lower()
        cat = seen_cats.get(key)
        if cat is None:   # gleichnamige Kategorien der KI zusammenfuehren
            quote = _s(c.get("source"), 2000) or None
            loc = locate(run.input_text, quote)
            cat = AiSuggestion(run_id=run.id, kind="category", position=len(seen_cats), name=name,
                               source_quote=quote, quote_start=loc and loc[0], quote_end=loc and loc[1])
            db.add(cat)
            db.flush()
            seen_cats[key] = cat
            seen_values[cat.id] = []
            count += 1
        existing = seen_values[cat.id]
        for v in (c.get("values") or [])[:MAX_VALUES]:
            if isinstance(v, dict):
                val, kind, quote = _s(v.get("value")), _kind(v.get("kind")), _s(v.get("source"), 2000) or None
            else:
                val, kind, quote = _s(v), "valid", None
            if not val or val.lower() in existing:
                continue
            existing.append(val.lower())
            loc = locate(run.input_text, quote)
            db.add(AiSuggestion(run_id=run.id, parent_id=cat.id, kind="value", position=len(existing) - 1,
                                name=val, value_kind=kind, source_quote=quote,
                                quote_start=loc and loc[0], quote_end=loc and loc[1]))
            count += 1
    return count


# ---------------------------------------------------------------------------
# Ausfuehren
# ---------------------------------------------------------------------------

def _execute(run_id: int, user_id: int) -> None:
    db = SessionLocal()
    try:
        run = db.get(AiRun, run_id)
        user = db.get(User, user_id)
        provider = db.get(AiProvider, run.provider_id) if run and run.provider_id else None
        if run is None:
            return
        if user is None or provider is None:
            run.status, run.error_code, run.finished_at = "failed", "provider_not_allowed", _now()
            db.commit()
            return
        steps: List[dict] = []

        def on_step(sr: ai_chain.StepResult) -> None:
            steps.append({"index": sr.index, "role": sr.role, "name": sr.name, "provider_name": sr.provider_name,
                          "model": sr.model, "output": sr.output, "input_tokens": sr.input_tokens,
                          "output_tokens": sr.output_tokens})
            run.steps_json = json.dumps(steps, ensure_ascii=False)
            run.total_tokens = sum(s["input_tokens"] + s["output_tokens"] for s in steps)
            db.commit()

        try:
            result = ai_chain.run_chain(db, user, provider, run.input_text, run.language, purpose="analysis",
                                        on_step=on_step)
        except ChainInvalid:   # gespeicherte Kette verletzt eine Regel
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
    except Exception:  # unerwarteter Fehler: Lauf nicht "running" haengen lassen
        db.rollback()
        run = db.get(AiRun, run_id)
        if run is not None and run.status == "running":
            run.status, run.error_code, run.finished_at = "failed", "internal_error", _now()
            db.commit()
        raise
    finally:
        with _lock:
            _active.discard(run_id)
        db.close()


def _thread_spawn(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, name="ai-analysis-run", daemon=True).start()


# Fuer Tests ersetzbar (z. B. sofort im selben Thread ausfuehren)
spawn: Callable[[Callable[[], None]], None] = _thread_spawn


def start(run_id: int, user_id: int) -> None:
    with _lock:
        _active.add(run_id)
    spawn(lambda: _execute(run_id, user_id))


def is_active(run_id: int) -> bool:
    with _lock:
        return run_id in _active


def mark_interrupted(db: Session, run: AiRun) -> None:
    """Lauf steht auf "running", aber kein Thread arbeitet mehr daran (z. B. nach Neustart)."""
    if run.status == "running" and not is_active(run.id):
        run.status, run.error_code, run.finished_at = "failed", "interrupted", _now()
        db.commit()
