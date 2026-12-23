"""Wertreferenzierung: Testfall-Werte sind mit dem Kategorie-Wert verknuepft.

Muster "Referenz + synchronisierter Text": ``testcase_values.value`` bleibt der angezeigte und
exportierte Text, ``testcase_values.value_id`` zeigt auf den Kategorie-Wert. So bleiben Exporte,
Abdeckung, Delta und Schnappschuesse unveraendert; nur Schreiber setzen zusaetzlich die Referenz.

Verknuepft wird ueber den Text: Werte sind je Kategorie eindeutig, also bestimmt
(Kategorie, Text) genau einen Wert. Freier Text bleibt unverknuepft (NULL).
"""
from __future__ import annotations

from typing import Iterable, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from . import models

_LINK_SQL = """
    UPDATE testcase_values
    SET value_id = (
        SELECT v.id FROM "values" v
        WHERE v.category_id = testcase_values.category_id AND v.value = testcase_values.value
        ORDER BY v.id LIMIT 1)
    WHERE value_id IS NULL AND category_id IS NOT NULL
"""


def link_all(conn) -> None:
    """Rueckfuellung beim Start: alle unverknuepften Testfall-Werte verknuepfen (idempotent)."""
    conn.exec_driver_sql(_LINK_SQL)


def link_generations(db: Session, generation_ids: Iterable[Optional[int]]) -> None:
    """Unverknuepfte Testfall-Werte der Generierungen mit dem passenden Kategorie-Wert verknuepfen.

    Wird von allen Wegen aufgerufen, auf denen Testfaelle entstehen (Generieren, stabile
    Neugenerierung, Lueckenschluss, Entscheidungstabelle, Orakel, Wiederherstellen).
    """
    ids = sorted({int(g) for g in generation_ids if g is not None})
    if not ids:
        return
    db.flush()
    params = {f"g{i}": gid for i, gid in enumerate(ids)}
    placeholders = ", ".join(f":g{i}" for i in range(len(ids)))
    db.execute(text(_LINK_SQL + f" AND testcase_id IN (SELECT id FROM testcases WHERE generation_id IN ({placeholders}))"),
               params)


def unlink_generations(db: Session, generation_ids: Iterable[Optional[int]]) -> None:
    """Verknuepfungen der Generierungen verwerfen (z. B. vor dem Neuverknuepfen eingespielter Daten)."""
    ids = sorted({int(g) for g in generation_ids if g is not None})
    if not ids:
        return
    db.flush()
    (db.query(models.TestCaseValue)
     .filter(models.TestCaseValue.testcase_id.in_(
         db.query(models.TestCase.id).filter(models.TestCase.generation_id.in_(ids))))
     .update({models.TestCaseValue.value_id: None}, synchronize_session=False))


def resolve(db: Session, category_id: Optional[int], value: str) -> Optional[int]:
    """ID des Kategorie-Werts mit diesem Text oder None (freier Text)."""
    if category_id is None:
        return None
    row = (db.query(models.Value.id)
           .filter(models.Value.category_id == category_id, models.Value.value == value)
           .order_by(models.Value.id).first())
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Offene Wertaenderungen: verknuepfter Wert heisst inzwischen anders
# ---------------------------------------------------------------------------

def _open_rows(db: Session, project_id: int):
    """(TestCaseValue, Value, generation_id) aller offenen Wertaenderungen eines Projekts."""
    return (db.query(models.TestCaseValue, models.Value, models.TestCase.generation_id)
            .join(models.Value, models.Value.id == models.TestCaseValue.value_id)
            .join(models.TestCase, models.TestCase.id == models.TestCaseValue.testcase_id)
            .join(models.Generation, models.Generation.id == models.TestCase.generation_id)
            .filter(models.Generation.project_id == project_id,
                    models.TestCaseValue.value != models.Value.value))


def open_counts_by_generation(db: Session, project_id: int) -> dict[int, int]:
    """Anzahl offener Wertaenderungen (Testfall-Werte) je Generierung."""
    from sqlalchemy import func
    rows = (db.query(models.TestCase.generation_id, func.count(models.TestCaseValue.id))
            .join(models.TestCaseValue, models.TestCaseValue.testcase_id == models.TestCase.id)
            .join(models.Value, models.Value.id == models.TestCaseValue.value_id)
            .join(models.Generation, models.Generation.id == models.TestCase.generation_id)
            .filter(models.Generation.project_id == project_id,
                    models.TestCaseValue.value != models.Value.value)
            .group_by(models.TestCase.generation_id).all())
    return {gid: n for gid, n in rows}


def open_updates(db: Session, project_id: int, generation_name) -> list[dict]:
    """Offene Wertaenderungen je (Wert, alter Text) mit Generierungen und Anzahl Testfall-Werte."""
    groups: dict[tuple[int, str], dict] = {}
    gens: dict[int, models.Generation] = {}
    for row, value, gid in _open_rows(db, project_id):
        key = (value.id, row.value)
        item = groups.get(key)
        if item is None:
            item = groups[key] = {
                "value_id": value.id, "category_id": value.category_id,
                "category_name": value.category.name if value.category else row.category_name,
                "old_value": row.value, "new_value": value.value, "testcases": 0, "_gens": {},
            }
        item["testcases"] += 1
        item["_gens"][gid] = item["_gens"].get(gid, 0) + 1
        if gid not in gens:
            gens[gid] = db.get(models.Generation, gid)
    items = []
    for item in groups.values():
        per_gen = item.pop("_gens")
        item["generations"] = [{"id": gid, "name": generation_name(gens[gid]), "testcases": n}
                               for gid, n in sorted(per_gen.items(), reverse=True)]
        items.append(item)
    items.sort(key=lambda i: (i["category_name"] or "", i["old_value"], i["new_value"]))
    return items


def apply_updates(db: Session, project_id: int, items: list[dict], user_id: Optional[int]) -> dict:
    """Ausgewaehlte offene Wertaenderungen in die Testfaelle uebernehmen (ein Aenderungssatz).

    ``items``: [{"value_id", "old_value", "generation_ids" (optional, sonst alle)}]
    Wirft LookupError, wenn ein Wert nicht zum Projekt gehoert.
    """
    import json
    from datetime import datetime, timezone

    from . import generation_snapshot
    from .routers.api_coverage import invalidate_generation_coverage

    now = datetime.now(timezone.utc)
    changes: list[list] = []
    touched: dict[int, models.Generation] = {}
    snapshots: dict[str, dict] = {}
    for item in items:
        value = db.get(models.Value, item["value_id"])
        if value is None or value.category is None or value.category.project_id != project_id:
            raise LookupError(item["value_id"])
        old, new = item["old_value"], value.value
        if old == new:
            continue
        query = (db.query(models.TestCaseValue, models.TestCase)
                 .join(models.TestCase, models.TestCase.id == models.TestCaseValue.testcase_id)
                 .join(models.Generation, models.Generation.id == models.TestCase.generation_id)
                 .filter(models.Generation.project_id == project_id,
                         models.TestCaseValue.value_id == value.id,
                         models.TestCaseValue.value == old))
        if item.get("generation_ids"):
            query = query.filter(models.TestCase.generation_id.in_(item["generation_ids"]))
        rows = query.all()
        for row, tc in rows:
            changes.append([row.id, old, new])
            row.value = new
            tc.last_modified_by = user_id
            tc.last_modified_at = now
            gen = touched.get(tc.generation_id)
            if gen is None:
                gen = touched[tc.generation_id] = db.get(models.Generation, tc.generation_id)
                snapshots[str(gen.id)] = {"snapshot": gen.model_snapshot, "hash": gen.model_hash}
        # Modellstand der Generierungen nachziehen: die Umbenennung ist dort erledigt
        for gid in {tc.generation_id for _, tc in rows}:
            gen = touched[gid]
            snap = generation_snapshot.stored(gen)
            if snap is not None and generation_snapshot.rename_value(snap, value.category_id, value.id, old, new):
                gen.model_snapshot = json.dumps(snap, ensure_ascii=False)
                gen.model_hash = generation_snapshot.fingerprint(snap)
    if not changes:
        return {"change_set_id": None, "updated": 0, "generations": []}
    for gen in touched.values():
        invalidate_generation_coverage(gen)
        snapshots[str(gen.id)]["new_hash"] = gen.model_hash
    cs = models.ValueChangeSet(project_id=project_id, created_by=user_id,
                               payload_json=json.dumps({"rows": changes, "generations": snapshots},
                                                       ensure_ascii=False))
    db.add(cs)
    db.flush()
    return {"change_set_id": cs.id, "updated": len(changes), "generations": sorted(touched)}


class AlreadyReverted(Exception):
    pass


def revert_change_set(db: Session, project_id: int, change_set_id: int, user_id: Optional[int]) -> dict:
    """Aenderungssatz zuruecknehmen. Zwischenzeitlich anders geaenderte Werte bleiben (skipped)."""
    import json
    from datetime import datetime, timezone

    from .routers.api_coverage import invalidate_generation_coverage

    cs = db.get(models.ValueChangeSet, change_set_id)
    if cs is None or cs.project_id != project_id:
        raise LookupError(change_set_id)
    if cs.reverted_at is not None:
        raise AlreadyReverted(change_set_id)
    payload = json.loads(cs.payload_json)
    now = datetime.now(timezone.utc)
    reverted = skipped = 0
    touched: dict[int, models.Generation] = {}
    for row_id, old, new in payload.get("rows", []):
        row = db.get(models.TestCaseValue, row_id)
        if row is None or row.value != new:
            skipped += 1
            continue
        row.value = old
        reverted += 1
        tc = row.testcase
        tc.last_modified_by = user_id
        tc.last_modified_at = now
        touched[tc.generation_id] = tc.generation
    for gid, info in (payload.get("generations") or {}).items():
        gen = db.get(models.Generation, int(gid))
        if gen is None or gen.project_id != project_id:
            continue
        if gen.model_hash == info.get("new_hash"):
            gen.model_snapshot = info.get("snapshot")
            gen.model_hash = info.get("hash")
        touched[gen.id] = gen
    for gen in touched.values():
        invalidate_generation_coverage(gen)
    cs.reverted_at = now
    db.flush()
    return {"reverted": reverted, "skipped": skipped}


# ---------------------------------------------------------------------------
# Umbenennen im Modell: Teile, die den Wert als Text speichern
# ---------------------------------------------------------------------------

# Zellen der Entscheidungstabelle mit fester Bedeutung (ja/nein/beliebig/Aktion) nie umbenennen
_DT_TOKENS = {"Y", "N", "-", "X", ""}


def rename_in_model(db: Session, category: models.Category, old: str, new: str) -> None:
    """Orakel-Ergebnisse, Seed-Zuordnungen und Entscheidungstabelle auf den neuen Text umstellen.

    Klassische Regeln zieht das Umbenennen selbst nach; Constraints und Orakel-Bedingungen
    verweisen bereits per ID. Testfaelle werden hier nie geaendert (Rueckfrage, apply_updates).
    """
    import json

    from .models.seed import SeedCase, SeedSet

    if category is None or old == new:
        return
    (db.query(models.OracleRule)
     .filter(models.OracleRule.result_category_id == category.id, models.OracleRule.result_value == old)
     .update({models.OracleRule.result_value: new}, synchronize_session=False))

    seed_cases = (db.query(SeedCase).join(SeedSet, SeedSet.id == SeedCase.seed_set_id)
                  .filter(SeedSet.project_id == category.project_id).all())
    for sc in seed_cases:
        try:
            assignment = json.loads(sc.assignment_json or "{}")
        except ValueError:
            continue
        if isinstance(assignment, dict) and assignment.get(category.name) == old:
            assignment[category.name] = new
            sc.assignment_json = json.dumps(assignment, ensure_ascii=False)

    if old in _DT_TOKENS:
        return
    state = db.get(models.DecisionTableState, category.project_id)
    if state is None:
        return
    try:
        data = json.loads(state.data or "{}")
    except ValueError:
        return
    key, hit = str(category.id), False
    for rule in data.get("rules") or []:
        for part in ("causes", "effects"):
            cells = rule.get(part)
            if isinstance(cells, dict) and cells.get(key) == old:
                cells[key] = new
                hit = True
    if hit:
        state.data = json.dumps(data, ensure_ascii=False)
