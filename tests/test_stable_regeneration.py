"""Stabile Neugenerierung: TC-IDs bleiben, Status je Testfall, nur fehlende Abdeckung wird ergaenzt."""
from itertools import combinations, product

import pytest

from app import models
from app.database import SessionLocal

MODEL = {"A": ["a1", "a2", "a3"], "B": ["b1", "b2"], "C": ["c1", "c2"]}


def _project(model, result=None):
    db = SessionLocal()
    p = models.Project(name="Stabil")
    db.add(p)
    db.flush()
    for i, (cat, vals) in enumerate(model.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        for j, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j))
    if result:
        c = models.Category(project_id=p.id, name=result, order_index=99, is_result=True)
        db.add(c)
        db.flush()
        db.add(models.Value(category_id=c.id, value="ok", order_index=0))
    db.commit()
    pid = p.id
    db.close()
    return pid


@pytest.fixture
def pid():
    return _project(MODEL)


def _generate(client, pid, strategy="pairwise"):
    r = client.post(f"/api/projects/{pid}/generate", json={"strategy": strategy, "apply_rules": True})
    assert r.status_code == 200, r.text
    return r.json()["generation_id"]


def _regenerate(client, gid):
    r = client.post(f"/api/generations/{gid}/regenerate")
    assert r.status_code == 201, r.text
    return r.json()


def _cases(client, gid):
    r = client.get(f"/api/generations/{gid}/testcases")
    assert r.status_code == 200, r.text
    return r.json()["testcases"]


def _by_name(client, gid):
    return {tc["name"]: tc for tc in _cases(client, gid)}


def _value(pid, cat, value):
    db = SessionLocal()
    v = (db.query(models.Value).join(models.Category)
         .filter(models.Category.project_id == pid, models.Category.name == cat, models.Value.value == value).one())
    db.close()
    return v.id


def _cat(pid, name):
    db = SessionLocal()
    cid = db.query(models.Category).filter_by(project_id=pid, name=name).one().id
    db.close()
    return cid


def _pairs_covered(cases, model):
    for c1, c2 in combinations(model, 2):
        for v1, v2 in product(model[c1], model[c2]):
            assert any(tc["assignments"][c1] == v1 and tc["assignments"][c2] == v2 for tc in cases), (c1, v1, c2, v2)


def test_unchanged_model_keeps_everything(auth_client, pid):
    gid = _generate(auth_client, pid)
    res = _regenerate(auth_client, gid)
    old, new = _by_name(auth_client, gid), _by_name(auth_client, res["generation_id"])
    assert res["counts"] == {"unchanged": len(old), "changed": 0, "new": 0, "removed": 0}
    assert set(new) == set(old)
    for name, tc in new.items():
        assert tc["assignments"] == old[name]["assignments"]
        assert tc["delta_status"] == "unchanged" and tc["delta_changes"] == []


def test_renamed_value_keeps_id_and_is_marked(auth_client, pid):
    gid = _generate(auth_client, pid)
    old = _by_name(auth_client, gid)
    r = auth_client.patch(f"/api/values/{_value(pid, 'A', 'a1')}/rename", json={"value": "a1neu"})
    assert r.status_code == 200, r.text
    res = _regenerate(auth_client, gid)
    new = _by_name(auth_client, res["generation_id"])
    assert res["counts"]["new"] == 0 and res["counts"]["removed"] == 0
    for name, tc in old.items():
        if tc["assignments"]["A"] == "a1":
            assert new[name]["assignments"]["A"] == "a1neu"
            assert new[name]["delta_status"] == "changed"
            assert new[name]["delta_changes"] == [{"category": "A", "old": "a1", "new": "a1neu", "reason": "renamed"}]
        else:
            assert new[name]["delta_status"] == "unchanged"


def test_removed_value_is_repaired_and_coverage_completed(auth_client, pid):
    gid = _generate(auth_client, pid)
    old = _by_name(auth_client, gid)
    assert auth_client.delete(f"/api/values/{_value(pid, 'A', 'a3')}").status_code in (200, 204)
    res = _regenerate(auth_client, gid)
    new = _cases(auth_client, res["generation_id"])
    names = {tc["name"]: tc for tc in new}
    for name, tc in old.items():
        if tc["assignments"]["A"] == "a3" and name in names:
            assert names[name]["delta_status"] == "changed"
            assert names[name]["delta_changes"][0]["reason"] == "value_removed"
            assert names[name]["assignments"]["A"] in ("a1", "a2")
    _pairs_covered(new, {"A": ["a1", "a2"], "B": ["b1", "b2"], "C": ["c1", "c2"]})
    assert res["counts"]["unchanged"] + res["counts"]["changed"] + res["counts"]["removed"] == len(old)


def test_new_value_adds_testcases_with_continued_names(auth_client, pid):
    gid = _generate(auth_client, pid)
    old = _by_name(auth_client, gid)
    r = auth_client.post(f"/api/categories/{_cat(pid, 'B')}/values", json={"value": "b3"})
    assert r.status_code == 200, r.text
    res = _regenerate(auth_client, gid)
    new = _cases(auth_client, res["generation_id"])
    added = [tc for tc in new if tc["delta_status"] == "new"]
    assert res["counts"]["unchanged"] == len(old) and len(added) == res["counts"]["new"] > 0
    n = len(old)
    assert [tc["name"] for tc in added] == [f"TC_{n + i}" for i in range(1, len(added) + 1)]
    _pairs_covered(new, {**MODEL, "B": ["b1", "b2", "b3"]})


def test_new_rule_repairs_violating_testcases(auth_client, pid):
    gid = _generate(auth_client, pid)
    old = _by_name(auth_client, gid)
    r = auth_client.post(f"/api/projects/{pid}/rules", json={
        "type": "exclude", "if_category_id": _cat(pid, "A"), "if_value": "a1",
        "then_category_id": _cat(pid, "B"), "then_value": "b1"})
    assert r.status_code == 201, r.text
    res = _regenerate(auth_client, gid)
    new = _by_name(auth_client, res["generation_id"])
    for tc in new.values():
        assert not (tc["assignments"]["A"] == "a1" and tc["assignments"]["B"] == "b1")
    hit = [n for n, tc in old.items() if tc["assignments"]["A"] == "a1" and tc["assignments"]["B"] == "b1"]
    assert hit
    for name in hit:
        if name in new:
            assert new[name]["delta_status"] == "changed"
            assert {c["reason"] for c in new[name]["delta_changes"]} == {"rule"}


def test_collapsed_testcases_are_removed_as_duplicates(auth_client):
    pid = _project({"A": ["a1", "a2"], "B": ["b1", "b2"]})
    gid = _generate(auth_client, pid, strategy="all")
    assert auth_client.delete(f"/api/values/{_value(pid, 'B', 'b2')}").status_code in (200, 204)
    res = _regenerate(auth_client, gid)
    assert res["counts"] == {"unchanged": 2, "changed": 0, "new": 0, "removed": 2}
    gens = auth_client.get(f"/api/projects/{pid}/generations").json()
    latest = gens[0]
    assert latest["base_generation_id"] == gid
    assert latest["delta_counts"] == res["counts"]
    r = auth_client.get(f"/api/generations/{res['generation_id']}/delta")
    assert r.status_code == 200, r.text
    removed = r.json()["removed"]
    assert {x["reason"] for x in removed} == {"duplicate"}


def test_manual_results_only_kept_for_unchanged_inputs(auth_client):
    pid = _project(MODEL, result="Ergebnis")
    gid = _generate(auth_client, pid)
    cases = _cases(auth_client, gid)
    for tc in cases:
        r = auth_client.patch(f"/api/testcases/{tc['id']}/assignments",
                              json={"category_name": "Ergebnis", "value": "ok"})
        assert r.status_code == 200, r.text
    assert auth_client.delete(f"/api/values/{_value(pid, 'A', 'a3')}").status_code in (200, 204)
    res = _regenerate(auth_client, gid)
    for tc in _cases(auth_client, res["generation_id"]):
        expected = "ok" if tc["delta_status"] == "unchanged" else ""
        assert tc["assignments"]["Ergebnis"] == expected, tc


def test_regenerate_errors(auth_client, pid):
    assert auth_client.post("/api/generations/999999/regenerate").status_code == 404
    db = SessionLocal()
    gen = models.Generation(project_id=pid, strategy="decision_table", name="ET")
    db.add(gen)
    db.commit()
    gid = gen.id
    db.close()
    r = auth_client.post(f"/api/generations/{gid}/regenerate")
    assert r.status_code == 422 and r.json()["detail"]["code"] == "regenerate_not_supported"


def test_delta_export_csv_and_json(auth_client):
    pid = _project({"A": ["a1", "a2"], "B": ["b1", "b2"]})
    gid = _generate(auth_client, pid, strategy="all")
    auth_client.patch(f"/api/values/{_value(pid, 'A', 'a1')}/rename", json={"value": "a1neu"})
    assert auth_client.delete(f"/api/values/{_value(pid, 'B', 'b2')}").status_code in (200, 204)
    new_gid = _regenerate(auth_client, gid)["generation_id"]

    r = auth_client.get(f"/api/generations/{new_gid}/delta/export?format=csv&lang=de")
    assert r.status_code == 200, r.text
    lines = r.content.decode("utf-8-sig").splitlines()
    assert lines[0] == "Status;Testfall;A;B;Aenderungen"
    assert "geaendert;TC_1;a1neu;b1;A: a1 → a1neu (umbenannt)" in lines
    assert not any(line.startswith("unveraendert;") for line in lines)
    assert sum(line.startswith("entfallen;") for line in lines) == 2

    r = auth_client.get(f"/api/generations/{new_gid}/delta/export?format=json&scope=all&lang=en")
    data = r.json()
    assert data["scope"] == "all" and data["base_generation_id"] == gid
    assert sorted(t["status"] for t in data["testcases"]) == ["changed", "removed", "removed", "unchanged"]

    assert auth_client.get(f"/api/generations/{gid}/delta").status_code == 404


def test_backup_keeps_delta_and_base(admin_client, db_session):
    pid = _project({"A": ["a1", "a2"], "B": ["b1", "b2"]})
    gid = _generate(admin_client, pid, strategy="all")
    assert admin_client.delete(f"/api/values/{_value(pid, 'B', 'b2')}").status_code in (200, 204)
    _regenerate(admin_client, gid)
    import io
    backup = admin_client.get("/api/backup")
    from app.services import reset_database_state
    reset_database_state(db_session)
    r = admin_client.post("/api/backup/restore",
                          files={"file": ("backup.zip", io.BytesIO(backup.content), "application/zip")}, data={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    new_pid = SessionLocal().query(models.Project).filter_by(name="Stabil").one().id
    latest, base = admin_client.get(f"/api/projects/{new_pid}/generations").json()
    assert latest["base_generation_id"] == base["id"]
    assert latest["delta_counts"] == {"unchanged": 2, "changed": 0, "new": 0, "removed": 2}
    assert {tc["delta_status"] for tc in _cases(admin_client, latest["id"])} == {"unchanged"}


def test_unnamed_base_uses_display_name(auth_client, pid):
    gid = _generate(auth_client, pid)
    new_gid = _regenerate(auth_client, gid)["generation_id"]
    delta = auth_client.get(f"/api/generations/{new_gid}/delta").json()
    assert delta["base_generation_name"].startswith(f"#{gid} ")
    latest = auth_client.get(f"/api/projects/{pid}/generations").json()[0]
    assert latest["name"] == f"Neugenerierung: {delta['base_generation_name']}"
