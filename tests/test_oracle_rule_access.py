"""Rechteprüfung der Orakel-Regeln: die ID wird in der Tabelle der Orakel-Regeln gesucht.

Früher wurde die Orakel-Regel-ID als Abhängigkeitsregel (Tabelle rules) aufgelöst. Gab es dort
eine Regel mit derselben ID in einem anderen Projekt, kam fälschlich 404.
"""
from app import models

COLLIDING_ID = 987_001


def _setup(db):
    a = models.Project(name="Orakel-Rechte-A")
    b = models.Project(name="Orakel-Rechte-B")
    db.add_all([a, b])
    db.flush()
    cat_a = models.Category(name="Ergebnis", project_id=a.id, order_index=0, is_result=True)
    cat_b1 = models.Category(name="X", project_id=b.id, order_index=0)
    cat_b2 = models.Category(name="Y", project_id=b.id, order_index=1)
    db.add_all([cat_a, cat_b1, cat_b2])
    db.flush()
    db.add(models.Value(value="ok", category_id=cat_a.id, order_index=0))
    db.add(models.Rule(id=COLLIDING_ID, project_id=b.id, type="exclude", if_category_id=cat_b1.id,
                       if_value="1", then_category_id=cat_b2.id, then_value="2"))
    db.add(models.OracleRule(id=COLLIDING_ID, project_id=a.id, name="R", order_index=0,
                             result_category_id=cat_a.id, result_value="ok", is_valid=True))
    db.commit()
    return a.id


def _cleanup(db):
    db.query(models.Rule).filter(models.Rule.id == COLLIDING_ID).delete()
    db.query(models.OracleRule).filter(models.OracleRule.id == COLLIDING_ID).delete()
    db.commit()


def test_delete_oracle_rule_not_confused_with_dependency_rule(auth_client, db_session):
    pid = _setup(db_session)
    try:
        r = auth_client.delete(f"/api/v1/projects/{pid}/oracle-rules/{COLLIDING_ID}")
        assert r.status_code == 204, r.text
    finally:
        _cleanup(db_session)


def test_update_oracle_rule_not_confused_with_dependency_rule(auth_client, db_session):
    pid = _setup(db_session)
    try:
        cat_id = db_session.query(models.Category.id).filter(
            models.Category.project_id == pid).scalar()
        r = auth_client.put(f"/api/v1/projects/{pid}/oracle-rules/{COLLIDING_ID}", json={
            "name": "R2", "condition": None, "result_category_id": cat_id, "result_value": "ok"})
        assert r.status_code == 200, r.text
    finally:
        _cleanup(db_session)
