"""Generierung und Grenzwertanalyse: Obergrenze, leere Kategorien, t-Staerke, vertauschte Grenzen."""
import itertools

_counter = itertools.count()


def _project(client, cats: dict) -> int:
    pid = client.post("/api/projects", json={"name": f"GenVal-{next(_counter)}"}).json()["id"]
    for i, (name, values) in enumerate(cats.items()):
        cid = client.post(f"/api/projects/{pid}/categories", json={"name": name, "order_index": i}).json()["id"]
        for v in values:
            assert client.post(f"/api/categories/{cid}/values", json={"value": v}).status_code == 200
    return pid


def test_limit_cannot_exceed_configured_maximum(auth_client, monkeypatch):
    monkeypatch.setenv("GREAT_MAX_TESTCASES", "20")
    pid = _project(auth_client, {"A": list("abcde"), "B": list("abcde"), "C": list("abcd")})  # 100 Kombinationen
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all", "limit": 1000})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["testcases"]) == 20 if "testcases" in body else body["count"] == 20
    assert any("20" in w for w in body["warnings"])


def test_limit_below_maximum_still_applies(auth_client, monkeypatch):
    monkeypatch.setenv("GREAT_MAX_TESTCASES", "50")
    pid = _project(auth_client, {"A": list("abcde"), "B": list("abcde"), "C": list("abcd")})
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all", "limit": 10})
    body = r.json()
    assert (len(body["testcases"]) if "testcases" in body else body["count"]) == 10


def test_empty_category_is_named(auth_client):
    pid = _project(auth_client, {"A": ["1", "2"], "B-leer": []})
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"})
    assert r.status_code == 400
    detail = r.json()["detail"]
    assert detail["code"] == "category_without_values"
    assert detail["categories"] == ["B-leer"]
    assert "B-leer" in detail["detail"]


def test_project_without_categories_keeps_message(auth_client):
    pid = _project(auth_client, {})
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"})
    assert r.status_code == 400
    assert r.json()["code"] == "project_needs_values"


def test_t_strength_above_category_count_warns(auth_client):
    pid = _project(auth_client, {"A": ["1", "2", "3"], "B": ["x", "y", "z"]})
    r = auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "t_wise", "t_strength": 5})
    assert r.status_code == 200
    warnings = r.json()["warnings"]
    assert any("5" in w and "2" in w for w in warnings), warnings


def test_bva_swapped_bounds_warn(auth_client):
    pid = _project(auth_client, {"Zahl": []})
    cid = auth_client.get(f"/api/projects/{pid}/categories").json()[0]["id"]
    r = auth_client.post(f"/api/categories/{cid}/bva", json={"min_val": 10, "max_val": 1})
    assert r.status_code == 200
    body = r.json()
    assert body["swapped"] is True
    assert body["warnings"]
    r = auth_client.post(f"/api/categories/{cid}/bva", json={"min_val": 20, "max_val": 30})
    assert r.json()["swapped"] is False and r.json()["warnings"] == []
