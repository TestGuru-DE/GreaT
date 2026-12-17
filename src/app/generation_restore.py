"""Rueckgaengig fuer das Loeschen einer Generierung.

Beim Loeschen mit ``undo=1`` liefert der Server die komplette Generierung (Testfaelle,
Werte, Ergebnisse) als signierten Schnappschuss. ``restore`` legt sie daraus neu an.
Die Signatur verhindert, dass ein Client veraenderte Daten (z. B. einen anderen
Ersteller) einschleust; der Schnappschuss gilt nur fuer sein Projekt und begrenzte Zeit.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import Session

from . import models, value_references
from .config import JWT_SECRET_KEY
from .models.auth import User
from .models.seed import SeedSet

MAX_AGE_SECONDS = 12 * 3600
_KEY = hmac.new(JWT_SECRET_KEY.encode(), b"generation-restore-v1", hashlib.sha256).digest()

_SKIP = {
    models.Generation: {"id", "project_id"},
    models.TestCase: {"id", "generation_id"},
    models.TestCaseValue: {"id", "testcase_id"},
}


class RestoreError(ValueError):
    """Schnappschuss ungueltig, abgelaufen oder fuer ein anderes Projekt."""


def _row(obj) -> dict:
    out: dict = {}
    for col in type(obj).__table__.columns:
        if col.name in _SKIP[type(obj)]:
            continue
        v = getattr(obj, col.name)
        out[col.name] = v.isoformat() if isinstance(v, datetime) else v
    return out


def _apply(obj, data: dict) -> None:
    for col in type(obj).__table__.columns:
        if col.name in _SKIP[type(obj)] or col.name not in data:
            continue
        v = data[col.name]
        if v is not None and isinstance(col.type, DateTime):
            v = datetime.fromisoformat(v)
        setattr(obj, col.name, v)


def _sign(data: dict) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hmac.new(_KEY, raw, hashlib.sha256).hexdigest()


def snapshot(db: Session, gen: models.Generation, display_name: str | None = None) -> dict:
    """Signierter Schnappschuss einer Generierung (vor dem Loeschen aufzurufen).
    ``display_name``: angezeigter Name; eine Generierung ohne eigenen Namen behaelt ihn
    beim Wiederherstellen, obwohl sich ihre Nummer aendert."""
    testcases = (db.query(models.TestCase).filter(models.TestCase.generation_id == gen.id)
                 .order_by(models.TestCase.id).all())
    data = {
        "project_id": gen.project_id,
        "generation_id": gen.id,
        "issued_at": int(time.time()),
        "generation": _row(gen),
        "display_name": display_name,
        "testcases": [
            {**_row(tc), "values": [_row(v) for v in sorted(tc.values, key=lambda x: x.id)]}
            for tc in testcases
        ],
    }
    return {"data": data, "signature": _sign(data)}


def _verify(pid: int, payload: dict) -> dict:
    data = payload.get("data") if isinstance(payload, dict) else None
    sig = payload.get("signature") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or not isinstance(sig, str):
        raise RestoreError()
    if not hmac.compare_digest(_sign(data), sig):
        raise RestoreError()
    if data.get("project_id") != pid:
        raise RestoreError()
    issued = data.get("issued_at")
    if not isinstance(issued, int) or not 0 <= time.time() - issued <= MAX_AGE_SECONDS:
        raise RestoreError()
    return data


def restore(db: Session, pid: int, payload: dict) -> models.Generation:
    """Legt die Generierung aus dem Schnappschuss neu an (neue IDs). Verweise auf
    inzwischen geloeschte Kategorien, Orakel-Regeln, Startwerte oder Nutzer entfallen;
    abgeleitete Generierungen zeigen wieder auf die wiederhergestellte Basis."""
    data = _verify(pid, payload)
    cats = {c for (c,) in db.query(models.Category.id).filter(models.Category.project_id == pid)}
    # Wertreferenzierung: nur Verknuepfungen auf Werte dieses Projekts in derselben Kategorie behalten
    value_cats = dict(db.query(models.Value.id, models.Value.category_id)
                      .filter(models.Value.category_id.in_(cats))) if cats else {}
    oracles = {o for (o,) in db.query(models.OracleRule.id).filter(models.OracleRule.project_id == pid)}
    users = {u for (u,) in db.query(User.id)}
    gens = {g for (g,) in db.query(models.Generation.id).filter(models.Generation.project_id == pid)}

    def keep(v, allowed):
        return v if v in allowed else None

    g_data = dict(data.get("generation") or {})
    for key in ("created_by", "last_modified_by"):
        g_data[key] = keep(g_data.get(key), users)
    ss = g_data.get("seed_set_id")
    g_data["seed_set_id"] = ss if ss is not None and (s := db.get(SeedSet, ss)) and s.project_id == pid else None
    g_data["base_generation_id"] = keep(g_data.get("base_generation_id"), gens)
    shown = data.get("display_name")
    if not g_data.get("name") and isinstance(shown, str) and shown.strip():
        g_data["name"] = shown.strip()[:300]

    gen = models.Generation(project_id=pid)
    _apply(gen, g_data)
    db.add(gen)
    db.flush()
    for tc_data in data.get("testcases") or []:
        tc = models.TestCase(generation_id=gen.id)
        _apply(tc, {**tc_data, "last_modified_by": keep(tc_data.get("last_modified_by"), users)})
        db.add(tc)
        db.flush()
        for v_data in tc_data.get("values") or []:
            val = models.TestCaseValue(testcase_id=tc.id)
            cat_id = keep(v_data.get("category_id"), cats)
            vid = v_data.get("value_id")
            _apply(val, {
                **v_data,
                "category_id": cat_id,
                "value_id": vid if cat_id is not None and value_cats.get(vid) == cat_id else None,
                "oracle_rule_id": keep(v_data.get("oracle_rule_id"), oracles),
                "last_modified_by": keep(v_data.get("last_modified_by"), users),
            })
            db.add(val)
    old_id = data.get("generation_id")
    if isinstance(old_id, int):
        (db.query(models.Generation)
         .filter(models.Generation.project_id == pid, models.Generation.base_generation_id == old_id)
         .update({models.Generation.base_generation_id: gen.id}, synchronize_session=False))
    value_references.link_generations(db, [gen.id])
    return gen
