"""Orakel-Regeln: WENN Bedingung ueber Eingaben DANN Ergebniskategorie = Wert.

Entscheidungen des PO: erste passende Regel gewinnt; von Hand eingetragene Ergebnisse
werden nie ueberschrieben; Abhaengigkeitsregeln mit Ergebnis lassen sich umwandeln.
"""
import io
import json
import zipfile

import pytest

from app import models
from app.database import SessionLocal


@pytest.fixture
def project():
    """Eingaben Gewicht (leicht/schwer) und Ziel (Inland/EU), Ergebnis Porto (frei)."""
    db = SessionLocal()
    p = models.Project(name="Orakel")
    db.add(p)
    db.flush()
    ids = {"pid": p.id}
    for i, (cat, vals, is_result) in enumerate([
        ("Gewicht", ["leicht", "schwer"], False),
        ("Ziel", ["Inland", "EU"], False),
        ("Porto", ["1,00", "5,00"], True),
    ]):
        c = models.Category(project_id=p.id, name=cat, order_index=i, is_result=is_result)
        db.add(c)
        db.flush()
        ids[cat] = c.id
        for j, v in enumerate(vals):
            val = models.Value(category_id=c.id, value=v, order_index=j)
            db.add(val)
            db.flush()
            ids[v] = val.id
    db.commit()
    db.close()
    return ids


def _eq(ids, cat, val):
    return {"op": "eq", "category_id": ids[cat], "value_id": ids[val]}


def _rule(client, ids, name, condition, value, cat="Porto"):
    r = client.post(f"/api/v1/projects/{ids['pid']}/oracle-rules", json={
        "name": name, "condition": condition, "result_category_id": ids[cat], "result_value": value})
    assert r.status_code == 201, r.text
    return r.json()


def _generate(client, ids):
    r = client.post(f"/api/projects/{ids['pid']}/generate", json={"strategy": "all"})
    assert r.status_code == 200, r.text
    return r.json()["generation_id"]


def _cases(client, gid):
    r = client.get(f"/api/generations/{gid}/testcases")
    assert r.status_code == 200, r.text
    body = r.json()
    rows = body["testcases"] if isinstance(body, dict) else body
    return {(tc["assignments"]["Gewicht"], tc["assignments"]["Ziel"]): tc for tc in rows}


def _porto(cases):
    return {k: tc["assignments"]["Porto"] for k, tc in cases.items()}


def test_generation_fills_results_first_match_wins(auth_client, project):
    _rule(auth_client, project, "Schwer ins Ausland", {"op": "and", "args": [
        _eq(project, "Gewicht", "schwer"), _eq(project, "Ziel", "EU")]}, "9,00")
    _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    _rule(auth_client, project, "Sonst", None, "1,00")
    cases = _cases(auth_client, _generate(auth_client, project))
    assert _porto(cases) == {
        ("leicht", "Inland"): "1,00", ("leicht", "EU"): "1,00",
        ("schwer", "Inland"): "5,00", ("schwer", "EU"): "9,00",
    }
    src = cases[("schwer", "EU")]["result_sources"]["Porto"]
    assert src == {"source": "oracle", "rule_name": "Schwer ins Ausland"}


def test_without_matching_rule_result_stays_empty(auth_client, project):
    _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    cases = _cases(auth_client, _generate(auth_client, project))
    assert cases[("leicht", "EU")]["assignments"]["Porto"] == ""
    assert "Porto" not in cases[("leicht", "EU")]["result_sources"]


def test_reorder_changes_winner_after_recalculation(auth_client, project):
    a = _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    b = _rule(auth_client, project, "EU", _eq(project, "Ziel", "EU"), "3,00")
    gid = _generate(auth_client, project)
    assert _porto(_cases(auth_client, gid))[("schwer", "EU")] == "5,00"
    r = auth_client.put(f"/api/v1/projects/{project['pid']}/oracle-rules/order", json={"ids": [b["id"], a["id"]]})
    assert r.status_code == 200, r.text
    assert [x["name"] for x in r.json()] == ["EU", "Schwer"]
    r = auth_client.post(f"/api/v1/projects/{project['pid']}/generations/{gid}/apply-oracle")
    assert r.status_code == 200, r.text
    assert _porto(_cases(auth_client, gid))[("schwer", "EU")] == "3,00"


def test_reorder_must_name_every_rule_once(auth_client, project):
    a = _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    _rule(auth_client, project, "EU", _eq(project, "Ziel", "EU"), "3,00")
    r = auth_client.put(f"/api/v1/projects/{project['pid']}/oracle-rules/order", json={"ids": [a["id"]]})
    assert r.status_code == 422


def test_manual_result_is_kept_and_cleared_cell_is_refilled(auth_client, project):
    _rule(auth_client, project, "Sonst", None, "1,00")
    gid = _generate(auth_client, project)
    tc = _cases(auth_client, gid)[("leicht", "Inland")]
    r = auth_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "Porto", "value": "2,50"})
    assert r.status_code == 200, r.text

    r = auth_client.post(f"/api/v1/projects/{project['pid']}/generations/{gid}/apply-oracle")
    assert r.json()["manual_kept"] == 1
    tc = _cases(auth_client, gid)[("leicht", "Inland")]
    assert tc["assignments"]["Porto"] == "2,50"
    assert tc["result_sources"]["Porto"] == {"source": "manual", "rule_name": None}

    # Geleerte Zelle darf wieder aus den Regeln gefuellt werden
    auth_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "Porto", "value": ""})
    auth_client.post(f"/api/v1/projects/{project['pid']}/generations/{gid}/apply-oracle")
    assert _cases(auth_client, gid)[("leicht", "Inland")]["assignments"]["Porto"] == "1,00"


def test_changed_rule_clears_stale_oracle_values(auth_client, project):
    rule = _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    gid = _generate(auth_client, project)
    r = auth_client.put(f"/api/v1/projects/{project['pid']}/oracle-rules/{rule['id']}", json={
        "name": "Schwer EU", "condition": {"op": "and", "args": [
            _eq(project, "Gewicht", "schwer"), _eq(project, "Ziel", "EU")]},
        "result_category_id": project["Porto"], "result_value": "6,00"})
    assert r.status_code == 200, r.text
    stats = auth_client.post(f"/api/v1/projects/{project['pid']}/generations/{gid}/apply-oracle").json()
    assert stats["cleared"] == 1
    porto = _porto(_cases(auth_client, gid))
    assert porto[("schwer", "Inland")] == "" and porto[("schwer", "EU")] == "6,00"


@pytest.mark.parametrize("bad", ["result_in_condition", "input_as_result", "foreign_value"])
def test_invalid_rules_are_rejected(auth_client, project, bad):
    body = {"name": "x", "condition": _eq(project, "Gewicht", "schwer"),
            "result_category_id": project["Porto"], "result_value": "1"}
    if bad == "result_in_condition":
        body["condition"] = _eq(project, "Porto", "1,00")
    elif bad == "input_as_result":
        body["result_category_id"] = project["Ziel"]
    else:
        body["condition"] = {"op": "eq", "category_id": project["Gewicht"], "value_id": project["EU"]}
    r = auth_client.post(f"/api/v1/projects/{project['pid']}/oracle-rules", json=body)
    assert r.status_code == 422, r.text


def test_parent_value_in_condition_matches_subclasses(auth_client, project):
    db = SessionLocal()
    child = models.Value(category_id=project["Gewicht"], value="schwer bis 5 kg",
                         parent_value_id=project["schwer"], order_index=5)
    db.add(child)
    db.commit()
    db.close()
    _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    cases = _cases(auth_client, _generate(auth_client, project))
    assert cases[("schwer bis 5 kg", "EU")]["assignments"]["Porto"] == "5,00"


def test_deleting_referenced_value_invalidates_rule(auth_client, project):
    rule = _rule(auth_client, project, "EU", _eq(project, "Ziel", "EU"), "3,00")
    r = auth_client.delete(f"/api/values/{project['EU']}")
    assert r.status_code == 200, r.text
    [listed] = auth_client.get(f"/api/v1/projects/{project['pid']}/oracle-rules").json()
    assert listed["id"] == rule["id"] and listed["is_valid"] is False


def test_deleting_result_category_removes_its_rules(auth_client, project):
    _rule(auth_client, project, "Sonst", None, "1,00")
    _generate(auth_client, project)
    r = auth_client.delete(f"/api/categories/{project['Porto']}")
    assert r.status_code == 200, r.text
    assert auth_client.get(f"/api/v1/projects/{project['pid']}/oracle-rules").json() == []


def test_dependency_rule_converts_to_oracle_rule(auth_client, project):
    db = SessionLocal()
    old = models.Rule(project_id=project["pid"], type="dependency", if_category_id=project["Ziel"],
                      if_value="EU", then_category_id=project["Porto"], then_value="5,00")
    db.add(old)
    db.commit()
    old_id = old.id
    db.close()
    r = auth_client.post(f"/api/v1/projects/{project['pid']}/oracle-rules/from-rule/{old_id}")
    assert r.status_code == 201, r.text
    assert r.json()["condition"] == _eq(project, "Ziel", "EU")
    assert r.json()["result_value"] == "5,00"
    db = SessionLocal()
    assert db.get(models.Rule, old_id) is None
    db.close()


def test_decision_table_generation_is_not_touched(auth_client, project):
    db = SessionLocal()
    gen = models.Generation(project_id=project["pid"], strategy="decision_table", name="ET")
    db.add(gen)
    db.commit()
    gid = gen.id
    db.close()
    r = auth_client.post(f"/api/v1/projects/{project['pid']}/generations/{gid}/apply-oracle")
    assert r.status_code == 422


def test_gap_fill_keeps_manual_results(auth_client, project):
    _rule(auth_client, project, "Sonst", None, "1,00")
    gid = _generate(auth_client, project)
    tc = _cases(auth_client, gid)[("schwer", "EU")]
    auth_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "Porto", "value": "7,00"})
    r = auth_client.post(f"/api/generations/{gid}/gap-fill", json={"strategy": "pairwise"})
    assert r.status_code == 200, r.text
    cases = _cases(auth_client, r.json()["new_generation_id"])
    assert cases[("schwer", "EU")]["assignments"]["Porto"] == "7,00"
    assert cases[("schwer", "EU")]["result_sources"]["Porto"]["source"] == "manual"
    assert cases[("leicht", "Inland")]["assignments"]["Porto"] == "1,00"


def test_model_file_roundtrip(auth_client, project):
    _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    _rule(auth_client, project, "Sonst", None, "1,00")
    r = auth_client.get(f"/api/v1/projects/{project['pid']}/model?format=json")
    assert r.status_code == 200, r.text
    model = r.json() if r.headers["content-type"].startswith("application/json") else json.loads(r.text)
    assert [x["name"] for x in model["oracleRules"]] == ["Schwer", "Sonst"]
    model["projectName"] = "Orakel-Kopie"
    r = auth_client.post("/api/v1/projects/import-model", content=json.dumps(model),
                         headers={"Content-Type": "application/json"})
    assert r.status_code in (200, 201), r.text
    new_pid = r.json()["projectId"]
    rules = auth_client.get(f"/api/v1/projects/{new_pid}/oracle-rules").json()
    assert [(x["name"], x["result_value"], x["is_valid"]) for x in rules] == [
        ("Schwer", "5,00", True), ("Sonst", "1,00", True)]
    assert rules[0]["condition"]["op"] == "eq"


def test_backup_roundtrip_keeps_rules_and_sources(admin_client, project):
    _rule(admin_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    gid = _generate(admin_client, project)
    tc = _cases(admin_client, gid)[("leicht", "EU")]
    admin_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "Porto", "value": "2,00"})

    backup = admin_client.get("/api/backup")
    assert backup.status_code == 200
    data = json.loads(zipfile.ZipFile(io.BytesIO(backup.content)).read("backup.json"))
    [proj] = [p for p in data["projects"] if p["name"] == "Orakel"]
    assert proj["oracle_rules"][0]["condition"]["category_id"] == "Gewicht"

    r = admin_client.post("/api/backup/restore", files={"file": ("backup.zip", backup.content, "application/zip")}, data={"current_password": "testpass123"})
    assert r.status_code == 200, r.text
    db = SessionLocal()
    try:
        p = db.query(models.Project).filter(models.Project.name == "Orakel").order_by(models.Project.id.desc()).first()
        [rule] = p.oracle_rules
        assert rule.is_valid and json.loads(rule.condition_json)["op"] == "eq"
        [gen] = p.generations
        rows = {(tc.name, v.category_name): v for tc in gen.testcases for v in tc.values}
        sources = {v.source for (_, cat), v in rows.items() if cat == "Porto" and v.value}
        assert sources == {"oracle", "manual"}
        assert all(v.oracle_rule_id == rule.id for v in rows.values() if v.source == "oracle")
    finally:
        db.close()


@pytest.mark.parametrize("fmt,expected", [
    ("gherkin", "5,00"),
    ("pytest", "expected_Porto"),
    ("xray-csv", "Porto: 5,00"),
])
def test_exports_contain_oracle_results(auth_client, project, fmt, expected):
    _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    gid = _generate(auth_client, project)
    r = auth_client.get(f"/api/generations/{gid}/export/{fmt}")
    assert r.status_code == 200, r.text
    assert expected in r.text
    if fmt == "pytest":
        assert "'5,00'" in r.text


def test_generate_with_inline_export_contains_results(auth_client, project):
    _rule(auth_client, project, "Sonst", None, "1,00")
    r = auth_client.post(f"/api/projects/{project['pid']}/generate?export=markdown&persist=false",
                         json={"strategy": "all"})
    assert r.status_code == 200, r.text
    assert "1,00" in r.text


# --- A2: Luecken und Widersprueche -----------------------------------------------------------

def _check(client, ids, gid):
    r = client.get(f"/api/v1/projects/{ids['pid']}/generations/{gid}/oracle-check")
    assert r.status_code == 200, r.text
    return r.json()


def _issues(body, kind):
    return sorted((i["testcase_name"], i["category_name"], tuple(r["name"] for r in i["rules"]))
                  for i in body["issues"] if i["kind"] == kind)


def test_check_reports_missing_results(auth_client, project):
    _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    gid = _generate(auth_client, project)
    body = _check(auth_client, project, gid)
    assert body["testcases"] == 4
    assert body["counts"] == {"missing": 2, "conflict": 0, "manual_differs": 0, "stale": 0}
    cases = _cases(auth_client, gid)
    light = {cases[("leicht", "Inland")]["id"], cases[("leicht", "EU")]["id"]}
    assert {i["testcase_id"] for i in body["issues"]} == light
    assert all(i["rules"] == [] for i in body["issues"])


def test_check_reports_conflicting_rules_but_not_the_fallback(auth_client, project):
    _rule(auth_client, project, "Schwer", _eq(project, "Gewicht", "schwer"), "5,00")
    _rule(auth_client, project, "EU", _eq(project, "Ziel", "EU"), "3,00")
    _rule(auth_client, project, "EU gleich", _eq(project, "Ziel", "EU"), "3,00")
    _rule(auth_client, project, "Sonst", None, "1,00")
    gid = _generate(auth_client, project)
    body = _check(auth_client, project, gid)
    assert body["counts"]["conflict"] == 1
    assert body["counts"]["missing"] == 0
    [conflict] = [i for i in body["issues"] if i["kind"] == "conflict"]
    assert conflict["testcase_id"] == _cases(auth_client, gid)[("schwer", "EU")]["id"]
    assert [(r["name"], r["value"]) for r in conflict["rules"]] == [
        ("Schwer", "5,00"), ("EU", "3,00"), ("EU gleich", "3,00")]


def test_check_reports_differing_manual_entry_and_stale_values(auth_client, project):
    rule = _rule(auth_client, project, "Sonst", None, "1,00")
    gid = _generate(auth_client, project)
    cases = _cases(auth_client, gid)
    tc = cases[("leicht", "Inland")]
    auth_client.patch(f"/api/testcases/{tc['id']}/assignments", json={"category_name": "Porto", "value": "2,50"})
    r = auth_client.put(f"/api/v1/projects/{project['pid']}/oracle-rules/{rule['id']}", json={
        "name": "Sonst", "condition": None, "result_category_id": project["Porto"], "result_value": "1,10"})
    assert r.status_code == 200, r.text

    body = _check(auth_client, project, gid)
    assert body["counts"] == {"missing": 0, "conflict": 0, "manual_differs": 1, "stale": 3}
    [manual] = [i for i in body["issues"] if i["kind"] == "manual_differs"]
    assert manual["testcase_id"] == tc["id"] and manual["value"] == "2,50"
    assert manual["rules"] == [{"id": rule["id"], "name": "Sonst", "value": "1,10"}]

    # Nach dem Neuberechnen ist nur noch der Handeintrag auffaellig; die Pruefung aendert nichts
    auth_client.post(f"/api/v1/projects/{project['pid']}/generations/{gid}/apply-oracle")
    assert _check(auth_client, project, gid)["counts"] == {
        "missing": 0, "conflict": 0, "manual_differs": 1, "stale": 0}


def test_check_lists_invalid_rules_and_rejects_decision_tables(auth_client, project):
    _rule(auth_client, project, "EU", _eq(project, "Ziel", "EU"), "3,00")
    auth_client.delete(f"/api/values/{project['EU']}")
    gid = _generate(auth_client, project)
    body = _check(auth_client, project, gid)
    assert [r["name"] for r in body["invalid_rules"]] == ["EU"]
    assert body["counts"]["missing"] == 2

    db = SessionLocal()
    try:
        gen = models.Generation(project_id=project["pid"], strategy="decision_table")
        db.add(gen)
        db.commit()
        dt_id = gen.id
    finally:
        db.close()
    r = auth_client.get(f"/api/v1/projects/{project['pid']}/generations/{dt_id}/oracle-check")
    assert r.status_code == 422


def test_check_without_rules_reports_every_cell_missing(auth_client, project):
    gid = _generate(auth_client, project)
    r = auth_client.get(f"/api/v1/projects/{project['pid']}/generations/{gid}/oracle-check")
    assert r.status_code == 200
    assert r.json()["counts"]["missing"] == 4


def test_values_without_source_from_older_versions_are_kept(auth_client, project):
    """Ergebnisse aus 2.0 (oder aus Abhaengigkeitsregeln) haben keine Herkunft und bleiben erhalten."""
    gid = _generate(auth_client, project)
    tc = _cases(auth_client, gid)[("leicht", "Inland")]
    db = SessionLocal()
    try:
        row = (db.query(models.TestCaseValue)
               .filter(models.TestCaseValue.testcase_id == tc["id"],
                       models.TestCaseValue.category_id == project["Porto"]).one())
        row.value, row.source, row.oracle_rule_id = "2,50", None, None
        db.commit()
    finally:
        db.close()
    _rule(auth_client, project, "Sonst", None, "1,00")

    r = auth_client.post(f"/api/v1/projects/{project['pid']}/generations/{gid}/apply-oracle")
    assert r.json()["manual_kept"] == 1 and r.json()["filled"] == 3
    assert _cases(auth_client, gid)[("leicht", "Inland")]["assignments"]["Porto"] == "2,50"
    [issue] = _check(auth_client, project, gid)["issues"]
    assert issue["kind"] == "manual_differs" and issue["value"] == "2,50"
