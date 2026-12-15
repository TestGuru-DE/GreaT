"""Exporte laden die Testfallwerte gesammelt (keine Abfrage je Testfall)."""
import pytest
from sqlalchemy import event

from app.database import engine


def _generation(client, name, values_a):
    pid = client.post("/api/projects", json={"name": name}).json()["id"]
    for cat, vals in (("A", values_a), ("B", ("b1", "b2"))):
        cid = client.post(f"/api/projects/{pid}/categories", json={"name": cat}).json()["id"]
        for v in vals:
            client.post(f"/api/categories/{cid}/values", json={"value": v})
    return client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"}).json()["generation_id"]


def _count(client, url):
    statements = []

    def before(conn, cursor, statement, *a):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", before)
    try:
        r = client.get(url)
    finally:
        event.remove(engine, "before_cursor_execute", before)
    assert r.status_code == 200, r.text
    return sum(1 for s in statements if "test_case_values" in s or "testcase_values" in s)


@pytest.mark.parametrize("suffix", ["export/json", "export/xlsx", "export/markdown"])
def test_export_queries_do_not_grow_with_testcases(auth_client, suffix):
    small = _generation(auth_client, f"N1-klein-{suffix}", ("a1",))
    large = _generation(auth_client, f"N1-gross-{suffix}", tuple(f"a{i}" for i in range(8)))
    assert _count(auth_client, f"/api/generations/{small}/{suffix}") == \
        _count(auth_client, f"/api/generations/{large}/{suffix}")


def test_generation_list_counts_testcases_in_one_query(auth_client):
    def count_for(pid):
        statements = []

        def before(conn, cursor, statement, *a):
            statements.append(statement)

        event.listen(engine, "before_cursor_execute", before)
        try:
            r = auth_client.get(f"/api/projects/{pid}/generations")
        finally:
            event.remove(engine, "before_cursor_execute", before)
        assert r.status_code == 200, r.text
        return sum(1 for s in statements if "count(" in s.lower() and "testcases" in s), r.json()

    gid = _generation(auth_client, "N1-Liste", ("a1", "a2"))
    from app.database import SessionLocal
    from app import models
    db = SessionLocal()
    try:
        pid = db.get(models.Generation, gid).project_id
    finally:
        db.close()
    one, _ = count_for(pid)
    for _ in range(3):
        auth_client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"})
    four, listing = count_for(pid)
    assert one == four
    assert [g["testcase_count"] for g in listing] == [4, 4, 4, 4]
