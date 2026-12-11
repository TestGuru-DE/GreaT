"""Massenbearbeitung von Werten im Kategoriebaum: anlegen, Eigenschaften, loeschen."""
import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def ids():
    db = SessionLocal()
    p = models.Project(name="Massenbearbeitung")
    db.add(p)
    db.flush()
    out = {"pid": p.id}
    for i, (cat, vals) in enumerate({"Zahlart": ["Karte", "Bar", "Rechnung"], "Land": ["DE", "AT"]}.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        out[cat] = c.id
        for j, v in enumerate(vals):
            val = models.Value(category_id=c.id, value=v, order_index=j, is_default=(j == 0))
            db.add(val)
            db.flush()
            out[v] = val.id
    db.commit()
    db.close()
    return out


def test_bulk_create_skips_existing_duplicates_and_blank(auth_client, ids):
    r = auth_client.post(f"/api/categories/{ids['Land']}/values/bulk",
                         json={"values": [" CH ", "DE", "", "FR", "CH", "  "]})
    assert r.status_code == 201, r.text
    body = r.json()
    assert [v["value"] for v in body["created"]] == ["CH", "FR"]
    assert body["skipped"] == ["DE", "CH"]
    listed = auth_client.get(f"/api/categories/{ids['Land']}/values").json()
    assert [v["value"] for v in listed] == ["DE", "AT", "CH", "FR"]
    assert [v["is_default"] for v in listed] == [True, False, False, False]


def test_bulk_create_first_value_becomes_default(auth_client, ids):
    cid = auth_client.post(f"/api/projects/{ids['pid']}/categories", json={"name": "Neu"}).json()["id"]
    created = auth_client.post(f"/api/categories/{cid}/values/bulk", json={"values": ["a", "b"]}).json()["created"]
    assert [v["is_default"] for v in created] == [True, False]


def test_bulk_create_rejects_too_long_and_unknown_category(auth_client, ids):
    assert auth_client.post(f"/api/categories/{ids['Land']}/values/bulk",
                            json={"values": ["x" * 501]}).status_code == 422
    assert auth_client.post("/api/categories/999999/values/bulk", json={"values": ["a"]}).status_code == 404


def test_bulk_properties(auth_client, ids):
    r = auth_client.patch(f"/api/projects/{ids['pid']}/values/properties", json={"items": [
        {"id": ids["Bar"], "risk_weight": 5, "allowed": False},
        {"id": ids["AT"], "risk_weight": 3},
    ]})
    assert r.status_code == 200, r.text
    got = {v["value"]: (v["risk_weight"], v["allowed"]) for v in r.json()}
    assert got == {"Bar": (5, False), "AT": (3, True)}
    db = SessionLocal()
    assert db.get(models.Value, ids["Bar"]).last_modified_by is not None
    db.close()


def test_bulk_properties_validates(auth_client, ids):
    pid = ids["pid"]
    assert auth_client.patch(f"/api/projects/{pid}/values/properties",
                             json={"items": [{"id": ids["Bar"], "risk_weight": 11}]}).status_code == 422
    assert auth_client.patch(f"/api/projects/{pid}/values/properties",
                             json={"items": [{"id": 999999, "risk_weight": 2}]}).status_code == 404
    # Wert aus fremdem Projekt
    db = SessionLocal()
    p2 = models.Project(name="Fremd")
    db.add(p2)
    db.commit()
    pid2 = p2.id
    db.close()
    r = auth_client.patch(f"/api/projects/{pid2}/values/properties",
                          json={"items": [{"id": ids["Bar"], "risk_weight": 2}]})
    assert r.status_code == 404
    db = SessionLocal()
    assert db.get(models.Value, ids["Bar"]).risk_weight == 1
    db.close()


def test_bulk_delete_removes_rules(auth_client, ids):
    pid = ids["pid"]
    auth_client.post(f"/api/projects/{pid}/rules", json={
        "type": "exclude", "if_category_id": ids["Zahlart"], "if_value": "Bar",
        "then_category_id": ids["Land"], "then_value": "AT"})
    r = auth_client.post(f"/api/projects/{pid}/values/delete", json={"value_ids": [ids["Bar"], ids["Rechnung"]]})
    assert r.status_code == 200, r.text
    assert sorted(r.json()["deleted"]) == sorted([ids["Bar"], ids["Rechnung"]])
    assert [v["value"] for v in auth_client.get(f"/api/categories/{ids['Zahlart']}/values").json()] == ["Karte"]
    assert auth_client.get(f"/api/projects/{pid}/rules").json() == []


def test_bulk_delete_asks_for_constraints_then_invalidates(auth_client, ids):
    pid = ids["pid"]
    c = auth_client.post(f"/api/v1/projects/{pid}/constraints", json={
        "name": "Bar verboten", "kind": "forbid",
        "expression": {"op": "eq", "category_id": ids["Zahlart"], "value_id": ids["Bar"]}})
    assert c.status_code in (200, 201), c.text
    r = auth_client.post(f"/api/projects/{pid}/values/delete", json={"value_ids": [ids["Bar"], ids["AT"]]})
    assert r.status_code == 409
    assert r.json()["detail"]["constraints"] == ["Bar verboten"]
    # nichts geloescht
    assert len(auth_client.get(f"/api/categories/{ids['Zahlart']}/values").json()) == 3
    r = auth_client.post(f"/api/projects/{pid}/values/delete",
                         json={"value_ids": [ids["Bar"], ids["AT"]], "force": True})
    assert r.status_code == 200 and r.json()["invalidated_constraints"] == ["Bar verboten"]


def test_bulk_delete_parent_and_child(auth_client, ids):
    db = SessionLocal()
    child = models.Value(category_id=ids["Zahlart"], value="Karte Visa", order_index=9,
                         parent_value_id=ids["Karte"])
    db.add(child)
    db.commit()
    child_id = child.id
    db.close()
    r = auth_client.post(f"/api/projects/{ids['pid']}/values/delete", json={"value_ids": [ids["Karte"], child_id]})
    assert r.status_code == 200, r.text
    assert [v["value"] for v in auth_client.get(f"/api/categories/{ids['Zahlart']}/values").json()] == ["Bar", "Rechnung"]
