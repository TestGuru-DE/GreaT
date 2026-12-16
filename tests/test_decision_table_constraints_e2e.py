"""Constraints der Entscheidungstabelle (E, O, I, R, M) wirken beim Generieren und
ueberstehen Modell-Export/-Import sowie Sicherung/Wiederherstellung.

E: hoechstens eine Ursache Y   O: genau eine Ursache Y   I: mindestens eine Ursache Y
R: Ursache 1 = Y verlangt Ursache 2 = Y                    M: Wirkung 1 = X maskiert Wirkung 2
"""
import io
import itertools
import json
import zipfile

import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def dt_project():
    db = SessionLocal()
    p = models.Project(name="DT Constraints")
    db.add(p)
    db.flush()
    ids = {}
    for i, (name, typ) in enumerate([("A", "cause"), ("B", "cause"), ("C", "cause"),
                                     ("W1", "effect"), ("W2", "effect")]):
        c = models.Category(project_id=p.id, name=name, order_index=i, category_type=typ)
        db.add(c)
        db.flush()
        for v in ("ja", "nein"):
            db.add(models.Value(category_id=c.id, value=v))
        ids[name] = c.id
    db.commit()
    pid = p.id
    db.close()
    return pid, ids


def _add(client, pid, ctype, targets):
    r = client.post("/api/decision-table/constraints",
                    json={"project_id": pid, "constraint_type": ctype, "targets": targets})
    assert r.status_code in (200, 201), r.text


def _rules(client, pid):
    r = client.post("/api/decision-table/generate", json={"project_id": pid})
    assert r.status_code == 200, r.text
    names = {c["id"]: c["name"] for c in r.json()["causes"]}
    return [{names[int(k)]: v for k, v in rule["causes"].items()} for rule in r.json()["rules"]]


ALL = [dict(zip("ABC", combo)) for combo in itertools.product("YN", repeat=3)]

CASES = {
    "E": (lambda ids: [ids["A"], ids["B"]], lambda r: [r["A"], r["B"]].count("Y") <= 1),
    "O": (lambda ids: [ids["A"], ids["B"], ids["C"]], lambda r: [r["A"], r["B"], r["C"]].count("Y") == 1),
    "I": (lambda ids: [ids["B"], ids["C"]], lambda r: "Y" in (r["B"], r["C"])),
    "R": (lambda ids: {"from": ids["A"], "to": ids["C"]}, lambda r: not (r["A"] == "Y" and r["C"] == "N")),
}


@pytest.mark.parametrize("ctype", list(CASES))
def test_constraint_filters_exactly_the_invalid_rules(auth_client, dt_project, ctype):
    pid, ids = dt_project
    targets, ok = CASES[ctype]
    _add(auth_client, pid, ctype, targets(ids))
    got = _rules(auth_client, pid)
    expected = [r for r in ALL if ok(r)]
    assert sorted(map(sorted, (r.items() for r in got))) == sorted(map(sorted, (r.items() for r in expected)))


def _all_constraints(client, pid, ids):
    for ctype, (targets, _) in CASES.items():
        if ctype != "O":  # O mit I/E zusammen waere zu streng fuer einen aussagekraeftigen Vergleich
            _add(client, pid, ctype, targets(ids))
    _add(client, pid, "M", {"from": ids["W1"], "to": ids["W2"]})


def _expected_with_all():
    return [r for r in ALL if all(ok(r) for c, (_, ok) in CASES.items() if c != "O")]


def test_constraints_survive_model_export_and_import(auth_client, dt_project):
    pid, ids = dt_project
    _all_constraints(auth_client, pid, ids)
    before = _rules(auth_client, pid)
    assert len(before) == len(_expected_with_all())

    exported = auth_client.get(f"/api/v1/projects/{pid}/model?format=yaml")
    assert exported.status_code == 200, exported.text
    imported = auth_client.post("/api/v1/projects/import-model?content_type=text/yaml",
                                content=exported.content, headers={"Content-Type": "text/yaml"})
    assert imported.status_code in (200, 201), imported.text
    new_pid = imported.json()["projectId"]
    assert new_pid and new_pid != pid

    types = sorted(c["type"] for c in auth_client.get(f"/api/decision-table/constraints/{new_pid}").json())
    assert types == ["E", "I", "M", "R"]
    after = _rules(auth_client, new_pid)
    assert sorted(map(sorted, (r.items() for r in after))) == sorted(map(sorted, (r.items() for r in before)))


def test_model_file_stores_category_names(auth_client, dt_project):
    pid, ids = dt_project
    _all_constraints(auth_client, pid, ids)
    data = auth_client.get(f"/api/v1/projects/{pid}/model?format=json").json()
    targets = {c["constraintType"]: c["targets"] for c in data["decisionConstraints"]}
    assert targets == {"E": ["A", "B"], "I": ["B", "C"], "R": {"from": "A", "to": "C"},
                       "M": {"from": "W1", "to": "W2"}}


def test_constraints_survive_backup_and_restore(admin_client, dt_project):
    pid, ids = dt_project
    _all_constraints(admin_client, pid, ids)
    before = _rules(admin_client, pid)

    backup = admin_client.get("/api/backup")
    assert backup.status_code == 200, backup.text
    data = json.loads(zipfile.ZipFile(io.BytesIO(backup.content)).read("backup.json"))
    proj = next(p for p in data["projects"] if p["name"] == "DT Constraints")
    assert {c["constraint_type"]: c["targets"] for c in proj["decision_constraints"]}["E"] == ["A", "B"]

    r = admin_client.post("/api/backup/restore",
                          files={"file": ("backup.zip", io.BytesIO(backup.content), "application/zip")}, data={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    new_pid = next(p["id"] for p in admin_client.get("/api/projects").json() if p["name"] == "DT Constraints")
    restored = admin_client.get(f"/api/decision-table/constraints/{new_pid}").json()
    assert sorted(c["type"] for c in restored) == ["E", "I", "M", "R"]
    after = _rules(admin_client, new_pid)
    assert sorted(map(sorted, (r.items() for r in after))) == sorted(map(sorted, (r.items() for r in before)))


def test_old_files_with_unknown_ids_are_skipped():
    from app.dt_constraint_targets import targets_from_names
    names = {"A": 10, "B": 11}
    assert targets_from_names(["A", "B"], names, names.values()) == [10, 11]
    assert targets_from_names([10, 11], names, names.values()) == [10, 11]     # alte Datei, IDs passen
    assert targets_from_names([3, 4], names, names.values()) is None          # alte Datei, fremde IDs
    assert targets_from_names({"from": "A", "to": "X"}, names, names.values()) is None
