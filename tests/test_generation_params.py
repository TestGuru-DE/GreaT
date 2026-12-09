"""Generierungen speichern ihre Parameter und den Ersteller; Liste zeigt sie, Neu-Generieren nutzt sie."""
import json

import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def pid():
    db = SessionLocal()
    p = models.Project(name="Parameter")
    db.add(p)
    db.flush()
    for i, (cat, vals) in enumerate({"A": ["a1", "a2", "ax"], "B": ["b1", "b2"], "C": ["c1", "c2"]}.items()):
        c = models.Category(project_id=p.id, name=cat, order_index=i)
        db.add(c)
        db.flush()
        for j, v in enumerate(vals):
            db.add(models.Value(category_id=c.id, value=v, order_index=j, allowed=v != "ax"))
    db.commit()
    pid = p.id
    db.close()
    return pid


def _generations(client, pid):
    r = client.get(f"/api/projects/{pid}/generations")
    assert r.status_code == 200, r.text
    return r.json()


def test_params_and_creator_are_listed(auth_client, pid):
    r = auth_client.post(f"/api/projects/{pid}/generate",
                         json={"strategy": "t_wise", "t_strength": 3, "limit": 50, "apply_rules": True})
    assert r.status_code == 200, r.text
    [g] = _generations(auth_client, pid)
    assert g["params"] == {"strategy": "t_wise", "t_strength": 3, "limit": 50,
                           "apply_rules": True, "single_error": True}
    assert g["created_by_name"] == "testuser"


def test_irrelevant_params_are_not_stored(auth_client, pid):
    # t_strength gilt nur fuer T-Wise, testcase_count nur fuer Risikobasiert
    auth_client.post(f"/api/projects/{pid}/generate",
                     json={"strategy": "pairwise", "testcase_count": 5, "single_error": False})
    [g] = _generations(auth_client, pid)
    assert g["params"] == {"strategy": "pairwise", "apply_rules": False, "single_error": False}


def test_rerun_with_stored_params_gives_same_testcases(auth_client, pid):
    first = auth_client.post(f"/api/projects/{pid}/generate",
                             json={"strategy": "pairwise", "seeds": [{"A": "a2", "B": "b2", "C": "c2"}]}).json()
    [g] = _generations(auth_client, pid)
    assert g["params"]["seeds"] == [{"A": "a2", "B": "b2", "C": "c2"}]
    second = auth_client.post(f"/api/projects/{pid}/generate", json=g["params"]).json()

    def cases(gid):
        tcs = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
        return [tc["assignments"] for tc in tcs]

    assert cases(first["generation_id"]) == cases(second["generation_id"])
    assert cases(second["generation_id"])[0] == {"A": "a2", "B": "b2", "C": "c2"}


def test_older_generations_without_params(auth_client, pid):
    db = SessionLocal()
    db.add(models.Generation(project_id=pid, strategy="each"))
    db.commit()
    db.close()
    [g] = _generations(auth_client, pid)
    assert g["params"] is None and g["created_by_name"] is None


def test_broken_params_json_is_ignored(auth_client, pid):
    db = SessionLocal()
    db.add(models.Generation(project_id=pid, strategy="each", params_json="{kaputt"))
    db.commit()
    db.close()
    [g] = _generations(auth_client, pid)
    assert g["params"] is None


def test_remap_seed_set_on_restore():
    from app.routers.api_backup import _remap_params_seed_set
    stored = json.dumps({"strategy": "pairwise", "seed_set_id": 7})
    assert json.loads(_remap_params_seed_set(stored, 42))["seed_set_id"] == 42
    assert "seed_set_id" not in json.loads(_remap_params_seed_set(stored, None))
    assert _remap_params_seed_set(None, 42) is None
    assert _remap_params_seed_set("{kaputt", 42) is None
