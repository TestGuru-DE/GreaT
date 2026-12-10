"""Story-Splitting ausfuehren: Kette ``split`` im Hintergrund, Ergebnis als Baum pruefbarer Teil-Stories.

- Beim Start entsteht ein Lauf mit Status ``queued``; ein Thread mit eigener Datenbank-Sitzung fuehrt
  ihn aus und speichert nach jedem Schritt den Dialog (wie beim KI-Review).
- Ergebnis: INVEST-Bewertung der Ausgangs-Story, Empfehlung (zerlegen ja/nein mit Begruendung) und
  die Teil-Stories mit Muster, Begruendung, INVEST-Bewertung und Abhaengigkeiten.
- Der Baum hat hoechstens zwei Ebenen unter der Ausgangs-Story; tiefere Teile haengen an ihrem
  Vorfahren auf Ebene 1. Unbekannte Eltern oder Ringe machen einen Teil zur Story auf Ebene 1.
- Laeuft ein Lauf nach einem Neustart nicht mehr (Thread weg), gilt er als abgebrochen (``interrupted``).
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Set

from sqlalchemy.orm import Session

from ..ai import chain as ai_chain
from ..ai.prompts import ChainInvalid
from ..database import SessionLocal
from ..models.ai import AiProvider
from ..models.auth import User
from ..models.review import StorySplitNode, StorySplitRun
from . import criteria, splitting
from .run import _rating, _s

MAX_NODES = 40
TITLE_MAX = 300
TEXT_MAX = 4000

_active: Set[int] = set()
_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _invest(raw: Any) -> Dict[str, int]:
    out: Dict[str, int] = {}
    if isinstance(raw, dict):
        for key, value in raw.items():
            k = str(key).strip().lower()
            r = _rating(value)
            if k in criteria.INVEST and r is not None:
                out[k] = r
    return out


def _bool(v: Any) -> Optional[bool]:
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and v.strip().lower() in ("true", "ja", "yes"):
        return True
    if isinstance(v, str) and v.strip().lower() in ("false", "nein", "no"):
        return False
    return None


def store_result(db: Session, run: StorySplitRun, result: Any) -> int:
    """Bewertung, Empfehlung und Teil-Stories aus dem JSON des Zusammenfuehrers speichern."""
    data = result if isinstance(result, dict) else {}
    assessment = data.get("assessment") if isinstance(data.get("assessment"), dict) else {}
    run.ratings_json = json.dumps(_invest(assessment.get("ratings")))
    run.split_needed = _bool(assessment.get("split"))
    run.assessment = _s(assessment.get("reason")) or None
    run.summary = _s(data.get("summary")) or None

    # Teile sammeln, Kennungen eindeutig machen
    parts: List[dict] = []
    seen: Set[str] = set()
    for x in data.get("stories") or []:
        if not isinstance(x, dict):
            continue
        text = _s(x.get("text"), TEXT_MAX)
        title = _s(x.get("title"), TITLE_MAX) or text[:80]
        if not title:
            continue
        ref = _s(x.get("ref"), 20)
        if not ref or ref in seen:
            ref = f"S{len(parts) + 1}"
            while ref in seen:
                ref += "'"
        seen.add(ref)
        parts.append({"ref": ref, "parent": _s(x.get("parent"), 20), "title": title, "text": text,
                      "pattern": splitting.normalize_pattern(x.get("pattern")),
                      "rationale": _s(x.get("rationale")) or None, "ratings": _invest(x.get("ratings")),
                      "depends_on": [_s(d, 20) for d in (x.get("depends_on") or []) if isinstance(d, (str, int))]})
        if len(parts) >= MAX_NODES:
            break

    by_ref = {p["ref"]: p for p in parts}

    def ancestors(p: dict) -> List[dict]:
        """Kette der Eltern von unten nach oben; bricht bei unbekanntem Elter oder Ring ab."""
        chain, cur, visited = [], p, {p["ref"]}
        while cur["parent"] in by_ref and cur["parent"] not in visited:
            cur = by_ref[cur["parent"]]
            visited.add(cur["ref"])
            chain.append(cur)
        if cur["parent"] in visited:            # Ring: als Story auf Ebene 1 behandeln
            return []
        return chain

    for p in parts:
        chain = ancestors(p)
        if not chain:
            p["parent"] = ""
        elif len(chain) >= splitting.MAX_LEVEL:  # zu tief: an den Vorfahren auf Ebene 1 haengen
            p["parent"] = chain[-1]["ref"]
    for p in parts:                            # Absicherung: Elter liegt immer auf Ebene 1
        for _ in range(MAX_NODES):
            if not p["parent"] or not by_ref[p["parent"]]["parent"]:
                break
            p["parent"] = by_ref[p["parent"]]["parent"]
        if p["parent"] and (by_ref[p["parent"]]["parent"] or p["parent"] == p["ref"]):
            p["parent"] = ""
    # Eltern einer Ebene-2-Story liegen jetzt immer auf Ebene 1; Ebene 1 zuerst anlegen
    nodes: Dict[str, StorySplitNode] = {}
    counters: Dict[str, int] = {}
    for p in sorted(parts, key=lambda p: 0 if not p["parent"] else 1):
        pos = counters.get(p["parent"], 0)
        counters[p["parent"]] = pos + 1
        node = StorySplitNode(run_id=run.id, parent_id=nodes[p["parent"]].id if p["parent"] else None,
                              position=pos, ref=p["ref"], title=p["title"], text=p["text"], pattern=p["pattern"],
                              rationale=p["rationale"], ratings_json=json.dumps(p["ratings"]), origin="ai")
        db.add(node)
        db.flush()
        nodes[p["ref"]] = node
    for p in parts:
        deps = [nodes[d].id for d in dict.fromkeys(p["depends_on"]) if d in nodes and d != p["ref"]]
        nodes[p["ref"]].depends_on_json = json.dumps(deps)
    return len(nodes)


def _execute_one(db: Session, run: StorySplitRun, user: User) -> None:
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

    extra = splitting.placeholders(json.loads(run.patterns_json or "[]"), run.language)
    try:
        result = ai_chain.run_chain(db, user, provider, run.input_text, run.language, purpose="split",
                                    on_step=on_step, on_start=on_start, chain="split", extra=extra)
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


def _execute(run_id: int, user_id: int) -> None:
    db = SessionLocal()
    try:
        run = db.get(StorySplitRun, run_id)
        if run is None or run.status != "queued":
            return
        user = db.get(User, user_id)
        if user is None:
            run.status, run.error_code, run.finished_at = "failed", "provider_not_allowed", _now()
            db.commit()
            return
        _execute_one(db, run, user)
    except Exception:  # unerwarteter Fehler: Lauf nicht haengen lassen
        db.rollback()
        run = db.get(StorySplitRun, run_id)
        if run is not None and run.status in ("queued", "running"):
            run.status, run.error_code, run.finished_at = "failed", "internal_error", _now()
            db.commit()
    finally:
        with _lock:
            _active.discard(run_id)
        db.close()


def _thread_spawn(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, name="ai-split-run", daemon=True).start()


# Fuer Tests ersetzbar (z. B. sofort im selben Thread ausfuehren)
spawn: Callable[[Callable[[], None]], None] = _thread_spawn


def start(run_id: int, user_id: int) -> None:
    with _lock:
        _active.add(run_id)
    spawn(lambda: _execute(run_id, user_id))


def is_active(run_id: int) -> bool:
    with _lock:
        return run_id in _active


def mark_interrupted(db: Session, run: StorySplitRun) -> None:
    """Lauf wartet oder laeuft, aber kein Thread arbeitet mehr daran (z. B. nach Neustart)."""
    if run.status in ("queued", "running") and not is_active(run.id):
        run.status, run.error_code, run.finished_at = "failed", "interrupted", _now()
        db.commit()
