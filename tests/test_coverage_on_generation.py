"""Abdeckung wird beim Anlegen einer Generierung berechnet und gespeichert.

GET /generations/{gid}/coverage liest die gespeicherte Abdeckung. Fehlt sie oder hat sie ein
altes Format (Altbestaende), wird wie bisher bei Bedarf berechnet, ohne in die Datenbank zu
schreiben. Aendert sich ein Testfall der Generierung, wird die gespeicherte Abdeckung verworfen.
"""
import itertools
import json

from app import models
from app.routers import api_coverage

_counter = itertools.count()


def _project(client, name=None):
    pid = client.post("/api/projects", json={"name": name or f"AbdeckungBeimErzeugen-{next(_counter)}"}).json()["id"]
    for cat, vals in (("A", ("a1", "a2")), ("B", ("b1", "b2")), ("C", ("c1", "c2"))):
        cid = client.post(f"/api/projects/{pid}/categories", json={"name": cat}).json()["id"]
        for v in vals:
            client.post(f"/api/categories/{cid}/values", json={"value": v})
    return pid


def _generate(client, pid, strategy="pairwise"):
    r = client.post(f"/api/projects/{pid}/generate", json={"strategy": strategy})
    assert r.status_code in (200, 201), r.text
    return r.json()["generation_id"]


def _meta(db, gid):
    db.expire_all()
    raw = db.get(models.Generation, gid).coverage_meta
    return json.loads(raw) if raw else None


def _clear_memory():
    with api_coverage._memory_lock:
        api_coverage._memory_cache.clear()


def _assert_stored(db, gid):
    meta = _meta(db, gid)
    assert meta is not None, "Abdeckung wurde beim Anlegen nicht gespeichert"
    gen = db.get(models.Generation, gid)
    assert meta["fingerprint"] == api_coverage.project_fingerprint(db, gen.project_id)
    assert "coverage_2wise" in meta["result"]
    return meta


def test_generate_stores_coverage(auth_client, db_session):
    pid = _project(auth_client)
    gid = _generate(auth_client, pid)
    meta = _assert_stored(db_session, gid)
    _clear_memory()
    r = auth_client.get(f"/api/generations/{gid}/coverage")
    assert r.status_code == 200
    body = r.json()
    assert body["cached"] is True
    assert body["generation_id"] == gid
    assert body["coverage_2wise"] == meta["result"]["coverage_2wise"]
    assert body["coverage_2wise"]["percentage"] == 100.0


def test_stored_coverage_matches_fresh_calculation(auth_client, db_session):
    pid = _project(auth_client)
    gid = _generate(auth_client, pid, strategy="each")
    stored = _assert_stored(db_session, gid)["result"]
    gen = db_session.get(models.Generation, gid)
    gen.coverage_meta = None
    db_session.commit()
    _clear_memory()
    fresh = auth_client.get(f"/api/generations/{gid}/coverage").json()
    assert fresh["cached"] is False
    for key in ("coverage_1wise", "coverage_2wise", "heatmap", "uncovered_tuples_2wise"):
        assert fresh[key] == stored[key]


def test_get_without_stored_coverage_computes_without_writing(auth_client, db_session):
    """Altbestand: keine gespeicherte Abdeckung -> Berechnung bei Bedarf, kein DB-Schreiben."""
    pid = _project(auth_client)
    gid = _generate(auth_client, pid)
    gen = db_session.get(models.Generation, gid)
    gen.coverage_meta = None
    db_session.commit()
    _clear_memory()
    r = auth_client.get(f"/api/generations/{gid}/coverage")
    assert r.status_code == 200 and r.json()["cached"] is False
    assert _meta(db_session, gid) is None


def test_get_with_old_format_computes_without_writing(auth_client, db_session):
    pid = _project(auth_client)
    gid = _generate(auth_client, pid)
    old = json.dumps({"fingerprint": "alt", "result": {"coverage_2wise": {"percentage": 1.0}}})
    gen = db_session.get(models.Generation, gid)
    gen.coverage_meta = old
    db_session.commit()
    _clear_memory()
    r = auth_client.get(f"/api/generations/{gid}/coverage")
    assert r.json()["cached"] is False
    assert r.json()["coverage_2wise"]["percentage"] == 100.0
    db_session.expire_all()
    assert db_session.get(models.Generation, gid).coverage_meta == old


def test_stable_regeneration_stores_coverage(auth_client, db_session):
    pid = _project(auth_client)
    gid = _generate(auth_client, pid)
    r = auth_client.post(f"/api/generations/{gid}/regenerate")
    assert r.status_code == 201, r.text
    _assert_stored(db_session, r.json()["generation_id"])


def test_gap_fill_stores_coverage(auth_client, db_session):
    pid = _project(auth_client)
    gid = _generate(auth_client, pid, strategy="each")
    r = auth_client.post(f"/api/generations/{gid}/gap-fill")
    assert r.status_code == 200, r.text
    _assert_stored(db_session, r.json()["new_generation_id"])


def test_decision_table_stores_coverage(auth_client, db_session):
    pid = auth_client.post("/api/projects", json={"name": f"DT-Abdeckung-{next(_counter)}"}).json()["id"]
    ids = {}
    for order, (name, kind) in enumerate([("U1", "cause"), ("U2", "cause"), ("W", "effect")]):
        cid = auth_client.post(f"/api/projects/{pid}/categories",
                               json={"name": name, "order_index": order}).json()["id"]
        auth_client.patch(f"/api/categories/{cid}/properties", json={"category_type": kind})
        for v in ("ja", "nein"):
            auth_client.post(f"/api/categories/{cid}/values", json={"value": v})
        ids[name] = str(cid)
    rules = [{"id": 1, "causes": {ids["U1"]: "Y", ids["U2"]: "Y"}, "effects": {ids["W"]: "X"}},
             {"id": 2, "causes": {ids["U1"]: "N", ids["U2"]: "-"}, "effects": {ids["W"]: None}}]
    assert auth_client.put(f"/api/decision-table/state/{pid}",
                           json={"effect_mode": "binary", "rules": rules}).status_code == 200
    r = auth_client.post(f"/api/decision-table/testcases/{pid}")
    assert r.status_code == 200, r.text
    _assert_stored(db_session, r.json()["generation_id"])


def test_restored_generation_has_coverage_with_new_id(auth_client, db_session):
    pid = _project(auth_client)
    gid = _generate(auth_client, pid)
    snap = auth_client.delete(f"/api/generations/{gid}?undo=true").json()["restore"]
    snap["data"]["generation"]["coverage_meta"] = None
    from app import generation_restore
    snap["signature"] = generation_restore._sign(snap["data"])
    r = auth_client.post(f"/api/projects/{pid}/generations/restore", json=snap)
    assert r.status_code == 201, r.text
    new_id = r.json()["id"]
    _assert_stored(db_session, new_id)
    _clear_memory()
    body = auth_client.get(f"/api/generations/{new_id}/coverage").json()
    assert body["cached"] is True and body["generation_id"] == new_id


def test_assignment_change_invalidates_stored_coverage(auth_client, db_session):
    pid = _project(auth_client)
    gid = _generate(auth_client, pid, strategy="each")
    before = auth_client.get(f"/api/generations/{gid}/coverage").json()
    assert before["cached"] is True
    tcs = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
    # Alle Testfaelle auf A=a1 setzen: a2 ist danach nicht mehr abgedeckt
    for tc in tcs:
        r = auth_client.patch(f"/api/testcases/{tc['id']}/assignments",
                              json={"category_name": "A", "value": "a1"})
        assert r.status_code == 200, r.text
    assert _meta(db_session, gid) is None
    after = auth_client.get(f"/api/generations/{gid}/coverage").json()
    assert after["cached"] is False
    assert after["coverage_1wise"]["covered"] < before["coverage_1wise"]["covered"]
