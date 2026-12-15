"""force_delete_value und force_delete_category behandeln historische Testfallwerte gleich.

Gewählt ist die nicht-destruktive Variante (wie die Lösch-Endpunkte der API): Die Werte
bereits erzeugter Testfälle bleiben erhalten.
"""
from app import models
from app.services import force_delete_category, force_delete_value


def _setup(db):
    p = models.Project(name="ForceDeleteHistorie")
    db.add(p)
    db.flush()
    cat = models.Category(name="Status", project_id=p.id, order_index=0)
    db.add(cat)
    db.flush()
    val = models.Value(value="Offen", category_id=cat.id, order_index=0)
    db.add(val)
    gen = models.Generation(project_id=p.id, strategy="all")
    db.add(gen)
    db.flush()
    tc = models.TestCase(generation_id=gen.id, name="TC1")
    db.add(tc)
    db.flush()
    tcv = models.TestCaseValue(testcase_id=tc.id, category_id=cat.id, category_name="Status", value="Offen")
    db.add(tcv)
    db.commit()
    return cat, val, tcv.id


def test_force_delete_value_keeps_historic_testcase_values(db_session):
    cat, val, tcv_id = _setup(db_session)
    force_delete_value(db_session, val.id)
    db_session.commit()
    tcv = db_session.get(models.TestCaseValue, tcv_id)
    assert tcv is not None
    assert tcv.value == "Offen"
    assert tcv.category_id == cat.id


def test_force_delete_category_keeps_historic_testcase_values(db_session):
    cat, _val, tcv_id = _setup(db_session)
    force_delete_category(db_session, cat.id)
    db_session.commit()
    tcv = db_session.get(models.TestCaseValue, tcv_id)
    assert tcv is not None
    assert tcv.value == "Offen"
    assert tcv.category_id is None
    assert tcv.category_name == "Status"
