"""Modellstand an der Generierung: Hinweis "Modell seitdem geaendert" und Unterschiede."""
import io
import json

import pytest

from app import generation_snapshot, models
from app.database import SessionLocal


@pytest.fixture
def pid():
    db = SessionLocal()
    p = models.Project(name="Schnappschuss")
    db.add(p)
    db.flush()
    for i, (cat, vals) in enumerate({"A": ["a1", "a2"], "B": ["b1", "b2"], "C": ["c1", "c2"]}.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        for j, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j))
    db.commit()
    pid = p.id
    db.close()
    return pid


def _generate(client, pid):
    r = client.post(f"/api/projects/{pid}/generate", json={"strategy": "pairwise"})
    assert r.status_code == 200, r.text
    return _latest(client, pid)


def _latest(client, pid):
    r = client.get(f"/api/projects/{pid}/generations")
    assert r.status_code == 200, r.text
    return r.json()[0]


def _diff(client, gid):
    r = client.get(f"/api/generations/{gid}/model-diff")
    assert r.status_code == 200, r.text
    return r.json()


def _cat(pid, name):
    db = SessionLocal()
    c = db.query(models.Category).filter_by(project_id=pid, name=name).one()
    db.close()
    return c.id


def _value(pid, cat, value):
    db = SessionLocal()
    v = (db.query(models.Value).join(models.Category)
         .filter(models.Category.project_id == pid, models.Category.name == cat, models.Value.value == value).one())
    db.close()
    return v.id


def test_new_generation_is_unchanged(auth_client, pid):
    g = _generate(auth_client, pid)
    assert g["model_changed"] is False
    d = _diff(auth_client, g["id"])
    assert d["available"] is True and d["changed"] is False and d["changes"] is None


def test_value_change_shows_hint_and_diff(auth_client, pid):
    g = _generate(auth_client, pid)
    vid = _value(pid, "A", "a1")
    db = SessionLocal()
    v = db.get(models.Value, vid)
    v.value = "a1neu"
    v.risk_weight = 5
    c = db.get(models.Category, _cat(pid, "B"))
    db.add(models.Value(category_id=c.id, value="b3", order_index=5))
    db.delete(db.get(models.Value, _value(pid, "C", "c2")))
    db.commit()
    db.close()

    assert _latest(auth_client, pid)["model_changed"] is True
    d = _diff(auth_client, g["id"])
    assert d["changed"] is True
    values = d["changes"]["values"]
    assert {"change": "renamed", "category": "A", "name": "a1neu", "old_name": "a1",
            "fields": [{"field": "risk", "old": 1, "new": 5}]} in values
    assert {"change": "added", "category": "B", "name": "b3"} in values
    assert {"change": "removed", "category": "C", "name": "c2"} in values


def test_rule_and_category_changes(auth_client, pid):
    g = _generate(auth_client, pid)
    r = auth_client.post(f"/api/projects/{pid}/rules", json={
        "type": "exclude", "if_category_id": _cat(pid, "A"), "if_value": "a1",
        "then_category_id": _cat(pid, "B"), "then_value": "b1"})
    assert r.status_code == 201, r.text
    db = SessionLocal()
    db.get(models.Category, _cat(pid, "C")).name = "Cneu"
    db.commit()
    db.close()

    changes = _diff(auth_client, g["id"])["changes"]
    assert changes["rules"] == [{"change": "added", "type": "exclude", "if_category": "A", "if_value": "a1",
                                 "then_category": "B", "then_value": "b1"}]
    assert changes["categories"] == [{"change": "renamed", "name": "Cneu", "old_name": "C", "fields": []}]


def test_reordering_is_no_change(auth_client, pid):
    g = _generate(auth_client, pid)
    db = SessionLocal()
    for c in db.query(models.Category).filter_by(project_id=pid):
        c.order_index = 10 - c.order_index
    db.commit()
    db.close()
    assert _latest(auth_client, pid)["model_changed"] is False


def test_undoing_a_change_clears_the_hint(auth_client, pid):
    _generate(auth_client, pid)
    vid = _value(pid, "A", "a2")
    for name in ("a2x", "a2"):
        db = SessionLocal()
        db.get(models.Value, vid).value = name
        db.commit()
        db.close()
    assert _latest(auth_client, pid)["model_changed"] is False


def test_old_generation_without_snapshot(auth_client, pid):
    db = SessionLocal()
    gen = models.Generation(project_id=pid, strategy="all", name="Alt")
    db.add(gen)
    db.commit()
    gid = gen.id
    db.close()
    assert next(g for g in auth_client.get(f"/api/projects/{pid}/generations").json()
                if g["id"] == gid)["model_changed"] is None
    assert _diff(auth_client, gid) == {"generation_id": gid, "available": False, "changed": None, "changes": None}


def test_unknown_generation_is_404(auth_client):
    assert auth_client.get("/api/generations/999999/model-diff").status_code == 404


def test_fingerprint_ignores_ids_in_expressions():
    """Gleiche Constraints mit anderen IDs (z. B. nach Wiederherstellen) ergeben denselben Fingerabdruck."""
    def snap(cid, vid):
        return {"categories": [{"id": cid, "name": "A", "is_result": False, "type": "standard", "risk": 1,
                                "values": [{"id": vid, "value": "a1", "risk": 1, "allowed": True,
                                            "vtype": "string", "default": False, "parent": None}]}],
                "rules": [], "oracle_rules": [],
                "constraints": [{"id": 1, "name": "K", "kind": "forbid", "valid": True,
                                 "expression": {"op": "eq", "category_id": cid, "value_id": vid}}]}
    assert generation_snapshot.fingerprint(snap(1, 2)) == generation_snapshot.fingerprint(snap(7, 9))
    assert generation_snapshot.fingerprint(snap(1, 2)) != generation_snapshot.fingerprint(
        {**snap(1, 2), "constraints": []})


def test_backup_restore_keeps_state(admin_client, db_session, pid):
    _generate(admin_client, pid)
    db = SessionLocal()
    db.query(models.Value).filter_by(id=_value(pid, "A", "a1")).one().value = "a1neu"
    db.commit()
    db.close()
    assert _latest(admin_client, pid)["model_changed"] is True

    backup = admin_client.get("/api/backup")
    assert backup.status_code == 200
    from app.services import reset_database_state
    reset_database_state(db_session)
    r = admin_client.post("/api/backup/restore",
                          files={"file": ("backup.zip", io.BytesIO(backup.content), "application/zip")}, data={"current_password": "testpass123"})
    assert r.status_code == 200, r.text

    db = SessionLocal()
    new_pid = db.query(models.Project).filter_by(name="Schnappschuss").one().id
    gen = db.query(models.Generation).filter_by(project_id=new_pid).one()
    snap = json.loads(gen.model_snapshot)
    cat_ids = {c.id for c in db.query(models.Category).filter_by(project_id=new_pid)}
    db.close()
    assert {c["id"] for c in snap["categories"]} == cat_ids        # IDs auf das neue Projekt umgeschrieben
    assert _latest(admin_client, new_pid)["model_changed"] is True
    changes = _diff(admin_client, gen.id)["changes"]
    # Nach dem Wiederherstellen wird ueber Namen zugeordnet: eine Umbenennung erscheint als neu + entfernt
    assert changes["values"] == [{"change": "added", "category": "A", "name": "a1neu"},
                                 {"change": "removed", "category": "A", "name": "a1"}]
    assert changes["categories"] == []
