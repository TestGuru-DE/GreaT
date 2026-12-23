"""Wertreferenzierung, Phase 1: geaenderte Kategorie-Werte in Testfaelle uebernehmen.

- Umbenennen eines Werts aendert das Modell (Regeln, Orakel-Ergebnisse, Seeds,
  Entscheidungstabelle), aber nie ungefragt die Testfaelle.
- Testfaelle, deren verknuepfter Wert inzwischen anders heisst, sind "offene Wertaenderungen".
  GET /projects/{pid}/value-updates listet sie (je Wert, mit Generierungen und Anzahl).
- POST .../value-updates/apply uebernimmt die ausgewaehlten Aenderungen (je Generierung waehlbar)
  und legt einen Aenderungssatz an; POST .../change-sets/{id}/revert nimmt ihn zurueck.
"""
import itertools
import json

from app import generation_snapshot, models

_counter = itertools.count()


def _project(client, cats=(("A", ("a1", "a2")), ("B", ("b1", "b2")))):
    pid = client.post("/api/projects", json={"name": f"Wertaenderung-{next(_counter)}"}).json()["id"]
    ids = {}
    for cat, vals in cats:
        cid = client.post(f"/api/projects/{pid}/categories", json={"name": cat}).json()["id"]
        ids[cat] = cid
        for v in vals:
            client.post(f"/api/categories/{cid}/values", json={"value": v})
    return pid, ids


def _vid(db, cid, value):
    db.expire_all()
    return db.query(models.Value).filter(models.Value.category_id == cid, models.Value.value == value).one().id


def _generate(client, pid, strategy="each"):
    r = client.post(f"/api/projects/{pid}/generate", json={"strategy": strategy})
    assert r.status_code in (200, 201), r.text
    return r.json()["generation_id"]


def _rename(client, vid, new):
    r = client.patch(f"/api/values/{vid}/rename", json={"value": new})
    assert r.status_code == 200, r.text


def _texts(db, gid, cid):
    db.expire_all()
    return sorted(r.value for r in db.query(models.TestCaseValue).join(models.TestCase)
                  .filter(models.TestCase.generation_id == gid, models.TestCaseValue.category_id == cid))


def _updates(client, pid):
    r = client.get(f"/api/projects/{pid}/value-updates")
    assert r.status_code == 200, r.text
    return r.json()["items"]


def _apply(client, pid, items):
    return client.post(f"/api/projects/{pid}/value-updates/apply", json={"items": items})


# ---------------------------------------------------------------------------
# Umbenennen aendert das Modell, nicht die Testfaelle
# ---------------------------------------------------------------------------

def test_rename_does_not_change_testcases_but_lists_open_update(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    vid = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, vid, "a1-neu")
    assert _texts(db_session, gid, ids["A"]) == ["a1", "a2"]
    items = _updates(auth_client, pid)
    assert len(items) == 1
    item = items[0]
    assert item["value_id"] == vid and item["category_id"] == ids["A"] and item["category_name"] == "A"
    assert item["old_value"] == "a1" and item["new_value"] == "a1-neu"
    assert item["testcases"] == 1
    assert [g["id"] for g in item["generations"]] == [gid]
    assert item["generations"][0]["testcases"] == 1 and item["generations"][0]["name"]


def test_several_renames_are_listed_separately_and_chains_collapse(auth_client, db_session):
    pid, ids = _project(auth_client)
    _generate(auth_client, pid)
    a1, b2 = _vid(db_session, ids["A"], "a1"), _vid(db_session, ids["B"], "b2")
    _rename(auth_client, a1, "x")
    _rename(auth_client, a1, "y")
    _rename(auth_client, b2, "b2-neu")
    items = {(i["old_value"], i["new_value"]) for i in _updates(auth_client, pid)}
    assert items == {("a1", "y"), ("b2", "b2-neu")}
    _rename(auth_client, a1, "a1")  # zurueck zum alten Namen: nichts mehr offen
    assert {(i["old_value"], i["new_value"]) for i in _updates(auth_client, pid)} == {("b2", "b2-neu")}


def test_rename_updates_oracle_results_seeds_and_decision_table(auth_client, db_session):
    pid, ids = _project(auth_client, cats=(("A", ("a1", "a2")), ("E", ("gut", "schlecht"))))
    auth_client.patch(f"/api/categories/{ids['E']}/properties", json={"is_result": True})
    a1, gut = _vid(db_session, ids["A"], "a1"), _vid(db_session, ids["E"], "gut")
    r = auth_client.post(f"/api/v1/projects/{pid}/oracle-rules", json={
        "name": "R1", "condition": {"op": "eq", "category_id": ids["A"], "value_id": a1},
        "result_category_id": ids["E"], "result_value": "gut"})
    assert r.status_code in (200, 201), r.text
    r = auth_client.post(f"/api/projects/{pid}/seed-sets", json={"name": "S", "seeds": [{"A": "a1"}]})
    assert r.status_code == 201, r.text
    ssid = r.json()["id"]

    _rename(auth_client, a1, "a1-neu")
    _rename(auth_client, gut, "sehr gut")

    db_session.expire_all()
    rule = db_session.query(models.OracleRule).filter(models.OracleRule.project_id == pid).one()
    assert rule.result_value == "sehr gut"
    seeds = auth_client.get(f"/api/projects/{pid}/seed-sets/{ssid}").json()["seed_cases"]
    assert seeds[0]["assignment_json"]["A"] == "a1-neu"


def test_rename_updates_decision_table_cells(auth_client, db_session):
    pid = auth_client.post("/api/projects", json={"name": f"DT-Umbenennen-{next(_counter)}"}).json()["id"]
    ids = {}
    for order, (name, kind, vals) in enumerate([("U", "cause", ("klein", "gross")),
                                                ("W", "effect", ("ok", "fehler"))]):
        cid = auth_client.post(f"/api/projects/{pid}/categories",
                               json={"name": name, "order_index": order}).json()["id"]
        auth_client.patch(f"/api/categories/{cid}/properties", json={"category_type": kind})
        for v in vals:
            auth_client.post(f"/api/categories/{cid}/values", json={"value": v})
        ids[name] = cid
    rules = [{"id": 1, "causes": {str(ids["U"]): "klein"}, "effects": {str(ids["W"]): "ok"}},
             {"id": 2, "causes": {str(ids["U"]): "gross"}, "effects": {str(ids["W"]): "fehler"}}]
    assert auth_client.put(f"/api/decision-table/state/{pid}",
                           json={"effect_mode": "text", "rules": rules}).status_code == 200
    _rename(auth_client, _vid(db_session, ids["U"], "klein"), "winzig")
    _rename(auth_client, _vid(db_session, ids["W"], "ok"), "in Ordnung")
    db_session.expire_all()
    data = json.loads(db_session.get(models.DecisionTableState, pid).data)
    assert data["rules"][0]["causes"][str(ids["U"])] == "winzig"
    assert data["rules"][0]["effects"][str(ids["W"])] == "in Ordnung"
    assert data["rules"][1]["causes"][str(ids["U"])] == "gross"


# ---------------------------------------------------------------------------
# Uebernehmen
# ---------------------------------------------------------------------------

def test_apply_selected_update_in_all_generations(auth_client, db_session):
    pid, ids = _project(auth_client)
    g1, g2 = _generate(auth_client, pid), _generate(auth_client, pid, "pairwise")
    a1, b1 = _vid(db_session, ids["A"], "a1"), _vid(db_session, ids["B"], "b1")
    _rename(auth_client, a1, "a1-neu")
    _rename(auth_client, b1, "b1-neu")
    r = _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["updated"] == len([t for t in _texts(db_session, g1, ids["A"]) + _texts(db_session, g2, ids["A"])
                                   if t == "a1-neu"])
    assert set(body["generations"]) == {g1, g2} and body["change_set_id"]
    assert "a1" not in _texts(db_session, g1, ids["A"]) + _texts(db_session, g2, ids["A"])
    assert "b1" in _texts(db_session, g1, ids["B"])  # nicht ausgewaehlt: bleibt offen
    assert [(i["old_value"], i["new_value"]) for i in _updates(auth_client, pid)] == [("b1", "b1-neu")]


def test_apply_only_chosen_generation(auth_client, db_session):
    pid, ids = _project(auth_client)
    g1, g2 = _generate(auth_client, pid), _generate(auth_client, pid)
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    r = _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1", "generation_ids": [g2]}])
    assert r.status_code == 200, r.text
    assert "a1-neu" in _texts(db_session, g2, ids["A"])
    assert "a1" in _texts(db_session, g1, ids["A"])
    items = _updates(auth_client, pid)
    assert len(items) == 1 and [g["id"] for g in items[0]["generations"]] == [g1]


def test_apply_keeps_free_text_and_other_categories(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    tc = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"][0]
    auth_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "A", "value": "a1 frei"})
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}])
    texts = _texts(db_session, gid, ids["A"])
    assert "a1 frei" in texts and "a1" not in texts


def test_apply_brings_generation_back_in_sync_with_model(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    gens = {g["id"]: g for g in auth_client.get(f"/api/projects/{pid}/generations").json()}
    assert gens[gid]["model_changed"] is True
    assert gens[gid]["value_updates"] == 1
    _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}])
    gens = {g["id"]: g for g in auth_client.get(f"/api/projects/{pid}/generations").json()}
    assert gens[gid]["model_changed"] is False
    assert gens[gid]["value_updates"] == 0


def test_apply_invalidates_stored_coverage(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    db_session.expire_all()
    assert db_session.get(models.Generation, gid).coverage_meta
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}])
    db_session.expire_all()
    assert db_session.get(models.Generation, gid).coverage_meta is None
    cov = auth_client.get(f"/api/generations/{gid}/coverage").json()
    assert cov["coverage_1wise"]["percentage"] == 100.0


def test_apply_stamps_audit_on_testcases(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}])
    db_session.expire_all()
    tc = (db_session.query(models.TestCase).join(models.TestCaseValue)
          .filter(models.TestCase.generation_id == gid, models.TestCaseValue.value == "a1-neu").one())
    assert tc.last_modified_at is not None and tc.last_modified_by is not None


def test_apply_rejects_value_of_other_project(auth_client, db_session):
    pid, _ = _project(auth_client)
    other, other_ids = _project(auth_client)
    _generate(auth_client, other)
    foreign = _vid(db_session, other_ids["A"], "a1")
    _rename(auth_client, foreign, "fremd")
    r = _apply(auth_client, pid, [{"value_id": foreign, "old_value": "a1"}])
    assert r.status_code == 404
    assert _updates(auth_client, other)  # fremdes Projekt unveraendert


def test_apply_requires_items(auth_client):
    pid, _ = _project(auth_client)
    assert _apply(auth_client, pid, []).status_code == 422


def test_apply_without_open_rows_changes_nothing(auth_client, db_session):
    pid, ids = _project(auth_client)
    _generate(auth_client, pid)
    a1 = _vid(db_session, ids["A"], "a1")
    r = _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}])
    assert r.status_code == 200 and r.json()["updated"] == 0 and r.json()["change_set_id"] is None


# ---------------------------------------------------------------------------
# Rueckgaengig
# ---------------------------------------------------------------------------

def test_revert_restores_texts_snapshot_and_open_update(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    db_session.expire_all()
    hash_before = db_session.get(models.Generation, gid).model_hash
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    cs = _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}]).json()["change_set_id"]
    r = auth_client.post(f"/api/projects/{pid}/value-updates/change-sets/{cs}/revert")
    assert r.status_code == 200, r.text
    assert r.json()["reverted"] == 1 and r.json()["skipped"] == 0
    assert "a1" in _texts(db_session, gid, ids["A"])
    db_session.expire_all()
    assert db_session.get(models.Generation, gid).model_hash == hash_before
    assert [(i["old_value"], i["new_value"]) for i in _updates(auth_client, pid)] == [("a1", "a1-neu")]
    # erneut zuruecknehmen ist nicht moeglich
    assert auth_client.post(f"/api/projects/{pid}/value-updates/change-sets/{cs}/revert").status_code == 409


def test_revert_skips_rows_changed_afterwards(auth_client, db_session):
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    cs = _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}]).json()["change_set_id"]
    db_session.expire_all()
    row = (db_session.query(models.TestCaseValue).join(models.TestCase)
           .filter(models.TestCase.generation_id == gid, models.TestCaseValue.value == "a1-neu").one())
    tc_id = row.testcase_id
    auth_client.patch(f"/api/testcases/{tc_id}/assignments", json={"category_name": "A", "value": "a2"})
    r = auth_client.post(f"/api/projects/{pid}/value-updates/change-sets/{cs}/revert")
    assert r.status_code == 200 and r.json() == {"reverted": 0, "skipped": 1}


def test_change_set_of_other_project_is_not_found(auth_client, db_session):
    pid, ids = _project(auth_client)
    other, _ = _project(auth_client)
    _generate(auth_client, pid)
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    cs = _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}]).json()["change_set_id"]
    assert auth_client.post(f"/api/projects/{other}/value-updates/change-sets/{cs}/revert").status_code == 404


def test_snapshot_patch_keeps_other_model_changes_visible(auth_client, db_session):
    """Nur die uebernommene Umbenennung gilt als erledigt; andere Modellaenderungen bleiben sichtbar."""
    pid, ids = _project(auth_client)
    gid = _generate(auth_client, pid)
    a1 = _vid(db_session, ids["A"], "a1")
    _rename(auth_client, a1, "a1-neu")
    auth_client.post(f"/api/categories/{ids['B']}/values", json={"value": "b3"})
    _apply(auth_client, pid, [{"value_id": a1, "old_value": "a1"}])
    db_session.expire_all()
    gen = db_session.get(models.Generation, gid)
    current = generation_snapshot.fingerprint(generation_snapshot.build(db_session, pid))
    assert generation_snapshot.changed(gen, current) is True
    snap = generation_snapshot.stored(gen)
    values_a = [v["value"] for c in snap["categories"] if c["id"] == ids["A"] for v in c["values"]]
    assert "a1-neu" in values_a and "a1" not in values_a
