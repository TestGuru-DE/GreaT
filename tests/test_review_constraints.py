"""Code-Review 2.4.1: Constraint-API (Regelumwandlung, Art ändern, Gültigkeit)."""


def _project(client, name):
    pid = client.post("/api/projects", json={"name": name}).json()["id"]
    cats, vals = {}, {}
    for idx, (cat, values) in enumerate((("Farbe", ("Rot", "Blau")), ("Groesse", ("Klein", "Gross")))):
        cats[cat] = client.post(f"/api/projects/{pid}/categories",
                                json={"name": cat, "order_index": idx}).json()["id"]
        for value in values:
            vals[value] = client.post(f"/api/categories/{cats[cat]}/values",
                                      json={"value": value}).json()["id"]
    return pid, cats, vals


def _constraint_violations(client, pid, assignment):
    resp = client.post(f"/api/projects/{pid}/testcases/check", json={"assignment": assignment})
    assert resp.status_code == 200, resp.text
    return [v for v in resp.json()["violations"] if v.startswith("Constraint:")]


# --- exclude -> forbid(and(if, then)) ----------------------------------------

def test_convert_exclude_forbids_only_the_combination(auth_client):
    pid, cats, vals = _project(auth_client, "Review-Exclude")
    rule = auth_client.post(f"/api/projects/{pid}/rules", json={
        "type": "exclude",
        "if_category_id": cats["Farbe"], "if_value": "Rot",
        "then_category_id": cats["Groesse"], "then_value": "Klein",
    }).json()

    resp = auth_client.post(f"/api/v1/projects/{pid}/constraints/convert-from-rule/{rule['id']}")
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["kind"] == "forbid"
    assert data["expression"] == {"op": "and", "args": [
        {"op": "eq", "category_id": cats["Farbe"], "value_id": vals["Rot"]},
        {"op": "eq", "category_id": cats["Groesse"], "value_id": vals["Klein"]},
    ]}

    # Rot bleibt mit Gross erlaubt, nur Rot+Klein ist verboten
    assert _constraint_violations(auth_client, pid, {"Farbe": "Rot", "Groesse": "Gross"}) == []
    assert _constraint_violations(auth_client, pid, {"Farbe": "Rot", "Groesse": "Klein"})


def test_convert_exclude_with_unknown_then_value_is_400(auth_client):
    pid, cats, _ = _project(auth_client, "Review-Exclude-400")
    rule = auth_client.post(f"/api/projects/{pid}/rules", json={
        "type": "exclude",
        "if_category_id": cats["Farbe"], "if_value": "Rot",
        "then_category_id": cats["Groesse"], "then_value": "Klein",
    }).json()
    # Zielwert verschwindet (z. B. umbenannt); die Umwandlung darf nicht still nur "Rot" verbieten
    values = auth_client.get(f"/api/categories/{cats['Groesse']}/values").json()
    klein = next(v for v in values if v["value"] == "Klein")
    auth_client.delete(f"/api/values/{klein['id']}?force=true")
    resp = auth_client.post(f"/api/v1/projects/{pid}/constraints/convert-from-rule/{rule['id']}")
    assert resp.status_code in (400, 404), resp.text


# --- Art (kind) ändern passt das AST an ------------------------------------

def _create(client, pid, payload):
    resp = client.post(f"/api/v1/projects/{pid}/constraints", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_change_implies_to_forbid_drops_consequence(auth_client):
    pid, cats, vals = _project(auth_client, "Review-Kind-1")
    cid = _create(auth_client, pid, {
        "name": "Rot braucht Klein", "kind": "implies",
        "expression": {"op": "eq", "category_id": cats["Farbe"], "value_id": vals["Rot"]},
        "consequence": {"op": "eq", "category_id": cats["Groesse"], "value_id": vals["Klein"]},
    })
    resp = auth_client.put(f"/api/v1/projects/{pid}/constraints/{cid}", json={"kind": "forbid"})
    assert resp.status_code == 200, resp.text
    assert resp.json()["kind"] == "forbid"
    assert resp.json()["consequence"] is None
    # Wirksam ist jetzt forbid(Rot): Rot ist in jeder Kombination verboten
    assert _constraint_violations(auth_client, pid, {"Farbe": "Rot", "Groesse": "Klein"})


def test_change_forbid_to_implies_without_consequence_is_400(auth_client):
    pid, cats, vals = _project(auth_client, "Review-Kind-2")
    cid = _create(auth_client, pid, {
        "name": "Kein Rot", "kind": "forbid",
        "expression": {"op": "eq", "category_id": cats["Farbe"], "value_id": vals["Rot"]},
    })
    resp = auth_client.put(f"/api/v1/projects/{pid}/constraints/{cid}", json={"kind": "implies"})
    assert resp.status_code == 400, resp.text
    assert auth_client.get(f"/api/v1/projects/{pid}/constraints/{cid}").json()["kind"] == "forbid"


def test_change_kind_only_updates_effective_rule(auth_client):
    pid, cats, vals = _project(auth_client, "Review-Kind-3")
    cid = _create(auth_client, pid, {
        "name": "Kein Rot", "kind": "forbid",
        "expression": {"op": "eq", "category_id": cats["Farbe"], "value_id": vals["Rot"]},
    })
    resp = auth_client.put(f"/api/v1/projects/{pid}/constraints/{cid}", json={
        "kind": "implies",
        "consequence": {"op": "eq", "category_id": cats["Groesse"], "value_id": vals["Klein"]},
    })
    assert resp.status_code == 200, resp.text
    # implies(Rot -> Klein): Rot+Klein ist jetzt erlaubt, Rot+Gross verboten
    assert _constraint_violations(auth_client, pid, {"Farbe": "Rot", "Groesse": "Klein"}) == []
    assert _constraint_violations(auth_client, pid, {"Farbe": "Rot", "Groesse": "Gross"})


# --- is_valid wird nicht vom Client übernommen ------------------------------

def test_client_cannot_mark_invalid_constraint_valid(auth_client):
    pid, cats, vals = _project(auth_client, "Review-Valid")
    cid = _create(auth_client, pid, {
        "name": "Kein Rot+Klein", "kind": "forbid",
        "expression": {"op": "and", "args": [
            {"op": "eq", "category_id": cats["Farbe"], "value_id": vals["Rot"]},
            {"op": "eq", "category_id": cats["Groesse"], "value_id": vals["Klein"]},
        ]},
    })
    assert auth_client.delete(f"/api/values/{vals['Klein']}?force=true").status_code in (200, 204)
    assert auth_client.get(f"/api/v1/projects/{pid}/constraints/{cid}").json()["is_valid"] is False

    resp = auth_client.put(f"/api/v1/projects/{pid}/constraints/{cid}", json={"is_valid": True})
    assert resp.status_code == 200, resp.text
    assert resp.json()["is_valid"] is False
    resp = auth_client.put(f"/api/v1/projects/{pid}/constraints/{cid}", json={"name": "Neu", "is_valid": True})
    assert resp.json()["is_valid"] is False


def test_client_may_still_mark_constraint_invalid(auth_client):
    pid, cats, vals = _project(auth_client, "Review-Invalid")
    cid = _create(auth_client, pid, {
        "name": "Kein Rot", "kind": "forbid",
        "expression": {"op": "eq", "category_id": cats["Farbe"], "value_id": vals["Rot"]},
    })
    resp = auth_client.put(f"/api/v1/projects/{pid}/constraints/{cid}", json={"is_valid": False})
    assert resp.status_code == 200
    assert resp.json()["is_valid"] is False
