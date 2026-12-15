"""Klassische Regeln bearbeiten und benennen; Hinweis auf tote Werte beim Speichern."""
import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def ids():
    db = SessionLocal()
    p = models.Project(name="Regeln bearbeiten")
    db.add(p)
    db.flush()
    out = {"pid": p.id}
    for i, (cat, vals) in enumerate({"Zahlart": ["Karte", "Bar"], "Land": ["DE", "AT"]}.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        out[cat] = c.id
        for j, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j))
    db.commit()
    db.close()
    return out


def _rule(ids, **kw):
    body = {"type": "exclude", "if_category_id": ids["Zahlart"], "if_value": "Bar",
            "then_category_id": ids["Land"], "then_value": "AT"}
    body.update(kw)
    return body


def test_create_with_name_and_list(auth_client, ids):
    r = auth_client.post(f"/api/projects/{ids['pid']}/rules", json=_rule(ids, name="  Kein Bargeld in AT "))
    assert r.status_code == 201, r.text
    assert r.json()["name"] == "Kein Bargeld in AT"
    assert r.json()["unreachable_values"] == [] and r.json()["unsatisfiable"] is False
    [listed] = auth_client.get(f"/api/projects/{ids['pid']}/rules").json()
    assert listed["name"] == "Kein Bargeld in AT"


def test_update_rule(auth_client, ids):
    rid = auth_client.post(f"/api/projects/{ids['pid']}/rules", json=_rule(ids)).json()["id"]
    r = auth_client.put(f"/api/projects/{ids['pid']}/rules/{rid}",
                        json=_rule(ids, type="combine", then_value=None, then_values=["DE"], name="Bar nur DE"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == rid and body["type"] == "combine" and body["name"] == "Bar nur DE"
    assert body["then_value"] == "" and body["then_values_json"] == '["DE"]'
    db = SessionLocal()
    rule = db.get(models.Rule, rid)
    assert rule.last_modified_by is not None and rule.last_modified_at is not None
    db.close()
    # Name wieder leeren
    r = auth_client.put(f"/api/projects/{ids['pid']}/rules/{rid}", json=_rule(ids, name=""))
    assert r.json()["name"] is None and r.json()["then_values_json"] is None


def test_update_keeps_own_rule_out_of_duplicate_check(auth_client, ids):
    pid = ids["pid"]
    first = auth_client.post(f"/api/projects/{pid}/rules", json=_rule(ids)).json()["id"]
    second = auth_client.post(f"/api/projects/{pid}/rules", json=_rule(ids, then_value="DE")).json()["id"]
    # Unveraendert speichern ist kein Duplikat
    assert auth_client.put(f"/api/projects/{pid}/rules/{first}", json=_rule(ids, name="x")).status_code == 200
    # Auf den Inhalt einer anderen Regel aendern schon
    r = auth_client.put(f"/api/projects/{pid}/rules/{second}", json=_rule(ids))
    assert r.status_code == 409


def test_update_validates_and_checks_project(auth_client, ids):
    pid = ids["pid"]
    rid = auth_client.post(f"/api/projects/{pid}/rules", json=_rule(ids)).json()["id"]
    assert auth_client.put(f"/api/projects/{pid}/rules/{rid}", json=_rule(ids, then_value="CH")).status_code == 400
    assert auth_client.put(f"/api/projects/{pid}/rules/999999", json=_rule(ids)).status_code == 404
    other = SessionLocal()
    p2 = models.Project(name="Fremd")
    other.add(p2)
    other.commit()
    pid2 = p2.id
    other.close()
    assert auth_client.put(f"/api/projects/{pid2}/rules/{rid}", json=_rule(ids)).status_code == 404


def test_dead_value_is_reported(auth_client, ids):
    pid = ids["pid"]
    auth_client.post(f"/api/projects/{pid}/rules", json=_rule(ids, then_value="AT"))
    r = auth_client.post(f"/api/projects/{pid}/rules", json=_rule(ids, then_value="DE"))
    assert r.status_code == 201, r.text
    assert r.json()["unreachable_values"] == [{"category": "Zahlart", "value": "Bar"}]


def test_name_survives_model_export_and_backup(auth_client, admin_client, ids, db_session):
    pid = ids["pid"]
    auth_client.post(f"/api/projects/{pid}/rules", json=_rule(ids, name="Benannt"))
    exported = auth_client.get(f"/api/v1/projects/{pid}/model?format=json")
    assert exported.status_code == 200, exported.text
    assert exported.json()["rules"][0]["name"] == "Benannt"
    import io
    backup = admin_client.get("/api/backup")
    from app.services import reset_database_state
    reset_database_state(db_session)
    r = admin_client.post("/api/backup/restore",
                          files={"file": ("backup.zip", io.BytesIO(backup.content), "application/zip")}, data={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    db = SessionLocal()
    rule = db.query(models.Rule).join(models.Project).filter(models.Project.name == "Regeln bearbeiten").one()
    assert rule.name == "Benannt"
    db.close()
