"""REQ-4024: Zuletzt geaendert (Name und Zeitpunkt) wird fuer Kategorien, Werte und Testfaelle ausgeliefert."""
import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def pid():
    db = SessionLocal()
    p = models.Project(name="Audit")
    db.add(p)
    db.flush()
    c = models.Category(project_id=p.id, name="Farbe", order_index=0)
    db.add(c)
    db.flush()
    db.add_all([models.Value(category_id=c.id, value="rot", order_index=0),
                models.Value(category_id=c.id, value="blau", order_index=1)])
    db.commit()
    pid = p.id
    db.close()
    return pid


def test_unchanged_entities_have_no_audit(auth_client, pid):
    [cat] = auth_client.get(f"/api/projects/{pid}/categories").json()
    assert cat["last_modified_at"] is None and cat["last_modified_by_name"] is None
    vals = auth_client.get(f"/api/categories/{cat['id']}/values").json()
    assert all(v["last_modified_by_name"] is None for v in vals)


def test_category_and_value_changes_show_editor(auth_client, pid):
    [cat] = auth_client.get(f"/api/projects/{pid}/categories").json()
    assert auth_client.patch(f"/api/categories/{cat['id']}/rename", json={"name": "Farbton"}).status_code == 200
    [cat] = auth_client.get(f"/api/projects/{pid}/categories").json()
    assert cat["last_modified_by_name"] == "testuser" and cat["last_modified_at"]

    rot = auth_client.get(f"/api/categories/{cat['id']}/values").json()[0]
    r = auth_client.patch(f"/api/values/{rot['id']}/properties", json={"risk_weight": 5})
    assert r.status_code == 200, r.text
    assert r.json()["last_modified_by_name"] == "testuser"
    vals = {v["value"]: v for v in auth_client.get(f"/api/categories/{cat['id']}/values").json()}
    assert vals["rot"]["last_modified_by_name"] == "testuser"
    assert vals["blau"]["last_modified_by_name"] is None


def test_testcase_assignment_change_is_audited(auth_client, pid):
    gid = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "each"}).json()["generation_id"]
    tcs = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
    assert all(tc["last_modified_by_name"] is None for tc in tcs)
    r = auth_client.patch(f"/api/testcases/{tcs[0]['id']}/assignments",
                          json={"category_name": "Farbe", "value": "blau"})
    assert r.status_code == 200, r.text
    tcs = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
    assert tcs[0]["last_modified_by_name"] == "testuser" and tcs[0]["last_modified_at"]
    assert tcs[1]["last_modified_by_name"] is None
