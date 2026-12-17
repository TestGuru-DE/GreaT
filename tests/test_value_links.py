"""Wertreferenzierung, Phase 0: Testfall-Werte sind mit dem Kategorie-Wert verknuepft.

Jeder Testfall-Wert, dessen Text einem Wert seiner Kategorie entspricht, traegt dessen ID
(``testcase_values.value_id``). Freier Text bleibt unverknuepft. Das gilt fuer alle Wege, auf
denen Testfaelle entstehen, und fuer Altbestaende (Rueckfuellung beim Start).
"""
import io
import itertools

from sqlalchemy import text

from app import generation_restore, models
from app.database import engine

_counter = itertools.count()


def _project(client, name=None, cats=(("A", ("a1", "a2")), ("B", ("b1", "b2")))):
    pid = client.post("/api/projects", json={"name": name or f"Wertverknuepfung-{next(_counter)}"}).json()["id"]
    ids = {}
    for cat, vals in cats:
        cid = client.post(f"/api/projects/{pid}/categories", json={"name": cat}).json()["id"]
        ids[cat] = cid
        for v in vals:
            client.post(f"/api/categories/{cid}/values", json={"value": v})
    return pid, ids


def _generate(client, pid, strategy="each"):
    r = client.post(f"/api/projects/{pid}/generate", json={"strategy": strategy})
    assert r.status_code in (200, 201), r.text
    return r.json()["generation_id"]


def _rows(db, gid):
    db.expire_all()
    return (db.query(models.TestCaseValue).join(models.TestCase)
            .filter(models.TestCase.generation_id == gid).all())


def _value_ids(db, category_id):
    return {v.value: v.id for v in db.query(models.Value).filter(models.Value.category_id == category_id)}


def _assert_linked(db, gid):
    rows = _rows(db, gid)
    assert rows, "Generierung ohne Testfall-Werte"
    for row in rows:
        if row.category_id is None:
            continue
        expected = _value_ids(db, row.category_id).get(row.value)
        assert row.value_id == expected, (row.category_name, row.value, row.value_id, expected)
    return rows


# ---------------------------------------------------------------------------
# Schema und Rueckfuellung
# ---------------------------------------------------------------------------

def test_testcase_values_have_value_id_column():
    with engine.connect() as conn:
        cols = {c[1] for c in conn.exec_driver_sql("PRAGMA table_info('testcase_values')").fetchall()}
    assert "value_id" in cols


def test_migration_backfills_value_id_for_existing_rows(auth_client, db_session):
    from app.main import _migrate_db
    pid, _ = _project(auth_client)
    gid = _generate(auth_client, pid)
    db_session.execute(text("UPDATE testcase_values SET value_id = NULL WHERE testcase_id IN "
                            "(SELECT id FROM testcases WHERE generation_id = :g)"), {"g": gid})
    db_session.commit()
    assert all(r.value_id is None for r in _rows(db_session, gid))
    _migrate_db()
    _assert_linked(db_session, gid)


def test_deleting_value_unlinks_testcase_values(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    vid = _value_ids(db_session, ids["A"])["a1"]
    assert auth_client.delete(f"/api/values/{vid}?force=true").status_code in (200, 204)
    rows = [r for r in _rows(db_session, gid) if r.value == "a1"]
    assert rows and all(r.value_id is None for r in rows)


# ---------------------------------------------------------------------------
# Alle Wege, auf denen Testfaelle entstehen
# ---------------------------------------------------------------------------

def test_generate_links_values(auth_client, db_session):
    pid, _ = _project(auth_client)
    for strategy in ("each", "pairwise", "all"):
        _assert_linked(db_session, _generate(auth_client, pid, strategy))


def test_stable_regeneration_links_values(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid, "pairwise")
    auth_client.post(f"/api/categories/{ids['A']}/values", json={"value": "a3"})
    r = auth_client.post(f"/api/generations/{gid}/regenerate")
    assert r.status_code == 201, r.text
    _assert_linked(db_session, r.json()["generation_id"])


def test_gap_fill_links_values(auth_client, db_session):
    pid, _ = _project(auth_client)
    gid = _generate(auth_client, pid, "each")
    r = auth_client.post(f"/api/generations/{gid}/gap-fill")
    assert r.status_code == 200, r.text
    _assert_linked(db_session, r.json()["new_generation_id"])


def test_decision_table_links_extended_entry_values(auth_client, db_session):
    pid = auth_client.post("/api/projects", json={"name": f"DT-Verknuepfung-{next(_counter)}"}).json()["id"]
    ids = {}
    for order, (name, kind, vals) in enumerate([("U1", "cause", ("klein", "gross")),
                                                ("W", "effect", ("ok", "fehler"))]):
        cid = auth_client.post(f"/api/projects/{pid}/categories",
                               json={"name": name, "order_index": order}).json()["id"]
        auth_client.patch(f"/api/categories/{cid}/properties", json={"category_type": kind})
        for v in vals:
            auth_client.post(f"/api/categories/{cid}/values", json={"value": v})
        ids[name] = str(cid)
    rules = [{"id": 1, "causes": {ids["U1"]: "klein"}, "effects": {ids["W"]: "ok"}},
             {"id": 2, "causes": {ids["U1"]: "gross"}, "effects": {ids["W"]: "fehler"}}]
    assert auth_client.put(f"/api/decision-table/state/{pid}",
                           json={"effect_mode": "text", "rules": rules}).status_code == 200
    r = auth_client.post(f"/api/decision-table/testcases/{pid}")
    assert r.status_code == 200, r.text
    rows = _assert_linked(db_session, r.json()["generation_id"])
    assert any(r.value == "klein" and r.value_id for r in rows)


def test_restored_generation_links_values(auth_client, db_session):
    pid, _ = _project(auth_client)
    gid = _generate(auth_client, pid)
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    r = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap)
    assert r.status_code == 201, r.text
    _assert_linked(db_session, r.json()["id"])


def test_restore_snapshot_with_foreign_value_id_is_relinked(auth_client, db_session):
    """Ein manipulierter Schnappschuss darf keine fremde value_id einschleusen."""
    pid, _ = _project(auth_client)
    other_pid, other_ids = _project(auth_client)
    foreign = _value_ids(db_session, other_ids["A"])["a1"]
    gid = _generate(auth_client, pid)
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    for tc in snap["data"]["testcases"]:
        for val in tc.get("values", []):
            val["value_id"] = foreign
    snap["signature"] = generation_restore._sign(snap["data"])
    r = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap)
    assert r.status_code == 201, r.text
    rows = _assert_linked(db_session, r.json()["id"])
    assert all(row.value_id != foreign for row in rows)


def test_oracle_results_link_values(auth_client, db_session):
    pid, ids = _project(auth_client, cats=(("A", ("a1", "a2")), ("E", ("gut", "schlecht"))))
    auth_client.patch(f"/api/categories/{ids['E']}/properties", json={"is_result": True})
    a1 = _value_ids(db_session, ids["A"])["a1"]
    r = auth_client.post(f"/api/v1/projects/{pid}/oracle-rules", json={
        "name": "R1", "condition": {"op": "eq", "category_id": ids["A"], "value_id": a1},
        "result_category_id": ids["E"], "result_value": "gut"})
    assert r.status_code in (200, 201), r.text
    gid = _generate(auth_client, pid)
    r = auth_client.post(f"/api/v1/projects/{pid}/generations/{gid}/apply-oracle")
    assert r.status_code == 200, r.text
    rows = _assert_linked(db_session, gid)
    assert any(row.value == "gut" and row.value_id for row in rows)


def test_backup_restore_links_values(admin_client, db_session):
    pid, _ = _project(admin_client, name=f"Sicherung-Verknuepfung-{next(_counter)}")
    _generate(admin_client, pid)
    backup = admin_client.get("/api/backup")
    assert backup.status_code == 200
    files = {"file": ("backup.zip", io.BytesIO(backup.content), "application/zip")}
    r = admin_client.post("/api/backup/restore", files=files, data={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    db_session.expire_all()
    gens = (db_session.query(models.Generation).join(models.Project)
            .filter(models.Project.name.like("Sicherung-Verknuepfung-%")).all())
    assert len(gens) >= 2
    for gen in gens:
        _assert_linked(db_session, gen.id)


# ---------------------------------------------------------------------------
# Manuelle Bearbeitung
# ---------------------------------------------------------------------------

def test_manual_assignment_links_known_value_and_unlinks_free_text(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    tc = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"][0]
    a2 = _value_ids(db_session, ids["A"])["a2"]

    r = auth_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "A", "value": "a2"})
    assert r.status_code == 200, r.text
    row = next(r for r in _rows(db_session, gid) if r.testcase_id == tc["id"] and r.category_id == ids["A"])
    assert row.value_id == a2

    r = auth_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "A", "value": "frei"})
    assert r.status_code == 200, r.text
    row = next(r for r in _rows(db_session, gid) if r.testcase_id == tc["id"] and r.category_id == ids["A"])
    assert row.value_id is None
