"""Entscheidungstabelle: speichern, in Testfaelle uebernehmen, als Tabelle exportieren,
in Backup und Modelldatei erhalten."""
import csv
import io
import itertools
import json

import pytest

_counter = itertools.count()


def _decision_project(client):
    """Zwei Ursachen (ja/nein), zwei Wirkungen; liefert (pid, ids)."""
    pid = client.post("/api/projects", json={"name": f"DT-{next(_counter)}"}).json()["id"]
    ids = {}
    for order, (name, kind, values) in enumerate([
        ("Kunde angemeldet", "cause", ["ja", "nein"]),
        ("Warenkorb voll", "cause", ["ja", "nein"]),
        ("Bestellung moeglich", "effect", ["ja", "nein"]),
        ("Hinweis", "effect", ["Anmelden", "Artikel waehlen", "keiner"]),
    ]):
        cid = client.post(f"/api/projects/{pid}/categories", json={"name": name, "order_index": order}).json()["id"]
        client.patch(f"/api/categories/{cid}/properties", json={"category_type": kind})
        for v in values:
            client.post(f"/api/categories/{cid}/values", json={"value": v})
        ids[name] = cid
    return pid, ids


def _rules(ids):
    a, b, ok, hint = (str(ids[n]) for n in ("Kunde angemeldet", "Warenkorb voll", "Bestellung moeglich", "Hinweis"))
    return [
        {"id": 1, "causes": {a: "Y", b: "Y"}, "effects": {ok: "X", hint: "keiner"}},
        {"id": 2, "causes": {a: "Y", b: "N"}, "effects": {ok: None, hint: "Artikel waehlen"}},
        {"id": 3, "causes": {a: "N", b: "-"}, "effects": {ok: None, hint: "Anmelden"}},
    ]


@pytest.fixture
def saved(auth_client):
    pid, ids = _decision_project(auth_client)
    resp = auth_client.put(f"/api/decision-table/state/{pid}", json={"effect_mode": "binary", "rules": _rules(ids)})
    assert resp.status_code == 200, resp.text
    return pid, ids


def test_state_is_saved_and_reloaded(auth_client, saved):
    pid, ids = saved
    state = auth_client.get(f"/api/decision-table/state/{pid}").json()
    assert state["saved"] is True and state["stale"] is False
    assert [r["causes"][str(ids["Kunde angemeldet"])] for r in state["rules"]] == ["Y", "Y", "N"]
    assert state["rules"][1]["effects"][str(ids["Bestellung moeglich"])] is None


def test_unsaved_project_returns_empty_state(auth_client):
    pid, _ = _decision_project(auth_client)
    state = auth_client.get(f"/api/decision-table/state/{pid}").json()
    assert state["saved"] is False and state["rules"] == []
    assert len(state["causes"]) == 2 and len(state["effects"]) == 2


def test_state_becomes_stale_when_causes_change(auth_client, saved):
    pid, _ = saved
    cid = auth_client.post(f"/api/projects/{pid}/categories", json={"name": "Gutschein"}).json()["id"]
    auth_client.patch(f"/api/categories/{cid}/properties", json={"category_type": "cause"})
    assert auth_client.get(f"/api/decision-table/state/{pid}").json()["stale"] is True
    resp = auth_client.post(f"/api/decision-table/testcases/{pid}")
    assert resp.status_code == 409
    assert resp.json()["detail"]["code"] == "decision_table_stale"


def test_testcases_one_per_rule_with_expected_results(auth_client, saved):
    pid, _ = saved
    resp = auth_client.post(f"/api/decision-table/testcases/{pid}", headers={"Accept-Language": "de"})
    assert resp.status_code == 200, resp.text
    gid = resp.json()["generation_id"]
    assert resp.json()["count"] == 3
    tcs = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
    assert [tc["assignments"] for tc in tcs] == [
        {"Kunde angemeldet": "ja", "Warenkorb voll": "ja", "Bestellung moeglich": "ja", "Hinweis": "keiner"},
        {"Kunde angemeldet": "ja", "Warenkorb voll": "nein", "Bestellung moeglich": "nein", "Hinweis": "Artikel waehlen"},
        {"Kunde angemeldet": "nein", "Warenkorb voll": "beliebig", "Bestellung moeglich": "nein", "Hinweis": "Anmelden"},
    ]


def test_dont_care_in_english(auth_client, saved):
    pid, _ = saved
    gid = auth_client.post(f"/api/decision-table/testcases/{pid}", headers={"Accept-Language": "en"}).json()["generation_id"]
    tcs = auth_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
    assert tcs[2]["assignments"]["Warenkorb voll"] == "any"


def test_testcases_without_saved_table_rejected(auth_client):
    pid, _ = _decision_project(auth_client)
    resp = auth_client.post(f"/api/decision-table/testcases/{pid}")
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "decision_table_empty"


@pytest.fixture
def generation(auth_client, saved):
    pid, _ = saved
    return auth_client.post(f"/api/decision-table/testcases/{pid}").json()["generation_id"]


def test_effects_are_expected_results_in_testmanagement_formats(auth_client, generation):
    rows = list(csv.DictReader(io.StringIO(
        auth_client.get(f"/api/generations/{generation}/export/xray-csv").content.decode("utf-8")), delimiter=";"))
    assert rows[0]["Expected Result"] == "Bestellung moeglich: ja; Hinweis: keiner"
    assert "Bestellung moeglich" not in rows[0]["Data"]


def test_effects_become_then_steps_in_gherkin(auth_client, generation):
    text = auth_client.get(f"/api/generations/{generation}/export/gherkin?lang=de").text
    assert "Dann" in text and "Bestellung moeglich" in text


@pytest.mark.parametrize("fmt", ["csv", "json", "xlsx", "json-data-driven", "gherkin", "pytest", "robot",
                                 "markdown", "xray-csv", "testrail-csv", "azuredevops-csv"])
def test_all_generation_formats_work(auth_client, generation, fmt):
    assert auth_client.get(f"/api/generations/{generation}/export/{fmt}").status_code == 200


def test_matrix_export_csv(auth_client, saved):
    pid, _ = saved
    resp = auth_client.get(f"/api/decision-table/export/{pid}/csv?lang=de")
    assert resp.status_code == 200
    rows = list(csv.reader(io.StringIO(resp.content.decode("utf-8-sig")), delimiter=";"))
    assert rows[0] == ["Regel", "R1", "R2", "R3"]
    assert rows[1][0] == "Bedingungen"
    assert rows[2] == ["Kunde angemeldet", "Y", "Y", "N"]
    assert rows[3] == ["Warenkorb voll", "Y", "N", "-"]
    assert rows[4][0] == "Aktionen"
    assert rows[5] == ["Bestellung moeglich", "X", "", ""]


def test_matrix_export_markdown_and_xlsx(auth_client, saved):
    pid, _ = saved
    md = auth_client.get(f"/api/decision-table/export/{pid}/markdown?lang=en").text
    assert md.startswith("| Rule | R1 | R2 | R3 |")
    assert "| **Conditions** |" in md
    xlsx = auth_client.get(f"/api/decision-table/export/{pid}/xlsx")
    assert xlsx.status_code == 200
    from openpyxl import load_workbook
    sheet = load_workbook(io.BytesIO(xlsx.content)).active
    assert [c.value for c in sheet[1]] == ["Regel", "R1", "R2", "R3"]


def test_matrix_export_unknown_format(auth_client, saved):
    pid, _ = saved
    assert auth_client.get(f"/api/decision-table/export/{pid}/pdf").status_code == 422


def test_decision_table_in_model_file_roundtrip(auth_client, saved):
    pid, _ = saved
    model = auth_client.get(f"/api/v1/projects/{pid}/model?format=json").json()
    assert model["decisionTable"]["effectMode"] == "binary"
    assert model["decisionTable"]["rules"][2]["causes"] == {"Kunde angemeldet": "N", "Warenkorb voll": "-"}
    model["projectName"] = f"DT-Kopie-{next(_counter)}"
    new_pid = auth_client.post("/api/v1/projects/import-model", content=json.dumps(model),
                               headers={"Content-Type": "application/json"}).json()["projectId"]
    copy = auth_client.get(f"/api/v1/projects/{new_pid}/model?format=json").json()
    assert copy["decisionTable"] == model["decisionTable"]


def test_model_update_keeps_decision_table(auth_client, saved):
    pid, _ = saved
    model = auth_client.get(f"/api/v1/projects/{pid}/model?format=json").json()
    del model["decisionTable"]  # Datei ohne Tabelle: vorhandene Tabelle bleibt erhalten
    assert auth_client.put(f"/api/v1/projects/{pid}/model", json=model).status_code == 200
    assert len(auth_client.get(f"/api/decision-table/state/{pid}").json()["rules"]) == 3


def test_model_without_decision_table_has_no_key(auth_client):
    pid = auth_client.post("/api/projects", json={"name": f"Flat-{next(_counter)}"}).json()["id"]
    assert "decisionTable" not in auth_client.get(f"/api/v1/projects/{pid}/model?format=json").json()


def test_backup_restores_decision_table(admin_client, saved):
    pid, _ = saved
    name = next(p["name"] for p in admin_client.get("/api/projects").json() if p["id"] == pid)
    backup = admin_client.get("/api/backup")
    assert backup.status_code == 200
    restore = admin_client.post("/api/backup/restore", files={"file": ("b.zip", io.BytesIO(backup.content), "application/zip")}, data={"current_password": "testpass123"})
    assert restore.status_code == 200, restore.text
    new_pid = next(p["id"] for p in admin_client.get("/api/projects").json() if p["name"] == name)
    assert len(admin_client.get(f"/api/decision-table/state/{new_pid}").json()["rules"]) == 3


def test_example_project_has_saved_table(admin_client):
    from app.database import SessionLocal
    from app.services import reset_database_state
    db = SessionLocal()
    try:
        reset_database_state(db)  # Beispiele frisch anlegen
    finally:
        db.close()
    pid = next(p["id"] for p in admin_client.get("/api/projects").json()
               if p["name"].startswith("Retourenabwicklung"))
    state = admin_client.get(f"/api/decision-table/state/{pid}").json()
    assert len(state["rules"]) == 8 and state["effect_mode"] == "text"
    gid = admin_client.post(f"/api/decision-table/testcases/{pid}").json()["generation_id"]
    tcs = admin_client.get(f"/api/generations/{gid}/testcases").json()["testcases"]
    assert tcs[0]["assignments"]["Kaufpreis erstatten"] == "voll"
