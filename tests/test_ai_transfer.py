"""Uebernahme gepruefter KI-Vorschlaege ins Projekt und Rueckverfolgbarkeit (Herkunft).

Es wird keine echte KI angesprochen (siehe test_ai_rules).
"""
import json
import sys

import pytest

from app import models
from app.database import SessionLocal
from app.models.ai import AiTrace

from test_ai_rules import _by_name, _clean, _rules_run, _set, _values_run, _accept_all_except  # noqa: F401

NAMES = ("KI Porto", "KI Vorschau", "KI Bestand", "KI Regeln", "KI Fremd", "KI Archiv", "KI ÄK", "KI Grenzen")


@pytest.fixture(autouse=True)
def _projects():
    def purge():
        db = SessionLocal()
        try:
            db.query(AiTrace).delete()
            for p in db.query(models.Project).filter(models.Project.name.in_(NAMES)):
                db.delete(p)
            db.commit()
        finally:
            db.close()
    purge()
    yield
    purge()


def _conftest():
    return next(m for n, m in list(sys.modules.items()) if n.split(".")[-1] == "conftest"
                and hasattr(m, "_make_token_client"))


def _transfer(client, aid, run_id, **data):
    return client.post(f"/api/ai/analyses/{aid}/runs/{run_id}/transfer", json=data)


def _accepted_values_run(admin_client, editor_client):
    pid, aid, run = _values_run(admin_client, editor_client)
    return pid, aid, _accept_all_except(editor_client, aid, run, rejected=("Welt",))


def _tree(project_id):
    db = SessionLocal()
    try:
        out = {}
        for c in db.query(models.Category).filter(models.Category.project_id == project_id):
            out[c.name] = {v.value: (v.allowed, v.parent_value.value if v.parent_value else None) for v in c.values}
        return out
    finally:
        db.close()


def test_transfer_into_new_project_with_refinements_and_trace(admin_client, editor_client):
    _, aid, run = _accepted_values_run(admin_client, editor_client)
    r = _transfer(editor_client, aid, run["id"], new_project_name="KI Porto")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["categories_created"] == 4 and out["values_created"] == 10 and out["dry_run"] is False
    tree = _tree(out["project_id"])
    assert tree["Gewicht"] == {"bis 20 kg": (True, None), "über 20 kg": (False, None),
                               "bis 5 kg": (True, "bis 20 kg"), "5 bis 20 kg": (True, "bis 20 kg")}
    assert set(tree["Ziel"]) == {"Inland", "EU"}                       # abgelehnter Wert fehlt
    # Ersteller darf das neue Projekt bearbeiten; Herkunft ist im Projekt lesbar
    traces = editor_client.get(f"/api/projects/{out['project_id']}/ai-traces").json()
    assert len(traces) == 14
    boundary = next(t for t in traces if t["element_name"] == "Gewicht = 5 bis 20 kg")
    assert boundary["note"] is None and boundary["analysis_id"] == aid and boundary["run_id"] == run["id"]
    inland = next(t for t in traces if t["element_name"] == "Ziel = Inland")
    assert inland["source_quote"] == "im Inland" and inland["requirement_title"] == "Story" and inland["exists"]
    # Der Lauf zeigt die Uebernahme
    again = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run['id']}").json()
    assert again["transfers"][0]["project_name"] == "KI Porto" and again["transfers"][0]["elements"] == 14


def test_dry_run_changes_nothing(admin_client, editor_client):
    _, aid, run = _accepted_values_run(admin_client, editor_client)
    out = _transfer(editor_client, aid, run["id"], new_project_name="KI Vorschau", dry_run=True).json()
    assert out["dry_run"] is True and out["categories_created"] == 4
    db = SessionLocal()
    try:
        assert db.query(models.Project).filter(models.Project.name == "KI Vorschau").first() is None
        assert db.query(AiTrace).count() == 0
    finally:
        db.close()


def test_existing_project_merges_by_name_and_repeat_is_idempotent(admin_client, editor_client):
    _, aid, run = _accepted_values_run(admin_client, editor_client)
    pid = editor_client.post("/api/projects", json={"name": "KI Bestand"}).json()["id"]
    cid = editor_client.post(f"/api/projects/{pid}/categories", json={"name": "gewicht"}).json()["id"]
    assert editor_client.post(f"/api/categories/{cid}/values", json={"value": "BIS 20 KG"}).status_code in (200, 201)
    out = _transfer(editor_client, aid, run["id"], project_id=pid).json()
    assert out["categories_reused"] == 1 and out["categories_created"] == 3
    assert out["values_reused"] == 1 and out["values_created"] == 9
    tree = _tree(pid)
    assert "Gewicht" not in tree and tree["gewicht"]["bis 5 kg"] == (True, "BIS 20 KG")
    again = _transfer(editor_client, aid, run["id"], project_id=pid).json()
    assert again["categories_created"] == again["values_created"] == 0
    assert len(editor_client.get(f"/api/projects/{pid}/ai-traces").json()) == 14       # keine doppelte Herkunft


def test_transfer_with_rules_run(admin_client, editor_client):
    aid, source, rules, _ = _rules_run(admin_client, editor_client)
    s = {(x["kind"], x["name"]): x for x in rules["suggestions"]}
    for key in (("constraint", "Kein Sperrgut in die EU"), ("constraint", "Versandart = Express"),
                ("constraint", "Unterklasse"), ("constraint", "Unbekannte Kategorie"),
                ("dt_rule", "R1"), ("dt_rule", "R2")):
        _set(editor_client, aid, s[key]["id"], status="accepted")
    # Bestehendes Projekt mit Entscheidungstabelle: Zeilen werden angehaengt
    pid = editor_client.post("/api/projects", json={"name": "KI Regeln"}).json()["id"]
    r = _transfer(editor_client, aid, source["id"], project_id=pid, rules_run_id=rules["id"])
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["constraints_created"] == 3 and out["constraints_skipped"] == 1
    assert "constraint_unresolved:Unbekannte Kategorie" in out["warnings"]
    assert out["roles_set"] == 3 and out["dt_rows_added"] == 2
    db = SessionLocal()
    try:
        cats = {c.name: c for c in db.query(models.Category).filter(models.Category.project_id == pid)}
        assert cats["Gewicht"].category_type == "cause" and cats["Preis"].category_type == "effect"
        vals = {(c.name, v.value): v.id for c in cats.values() for v in c.values}
        cons = {c.name: json.loads(c.expression_json) for c in db.query(models.Constraint)
                .filter(models.Constraint.project_id == pid)}
        assert cons["Kein Sperrgut in die EU"] == {"kind": "forbid", "condition": {"op": "and", "args": [
            {"op": "eq", "category_id": cats["Gewicht"].id, "value_id": vals[("Gewicht", "über 20 kg")]},
            {"op": "eq", "category_id": cats["Ziel"].id, "value_id": vals[("Ziel", "EU")]}]}}
        assert cons["Versandart = Express"]["consequence"]["value_id"] == vals[("Ziel", "Inland")]
        assert cons["Unterklasse"]["condition"]["op"] == "in"
        state = db.get(models.DecisionTableState, pid)
        assert state.effect_mode == "text"
        rows = json.loads(state.data)["rules"]
        g, z, p = str(cats["Gewicht"].id), str(cats["Ziel"].id), str(cats["Preis"].id)
        assert rows[0]["causes"] == {g: "bis 20 kg", z: "Inland"} and rows[0]["effects"] == {p: "6,99 EUR"}
        assert rows[1]["causes"][z] == "EU"
    finally:
        db.close()
    # Wiederholen: Constraints gibt es schon, Zeilen sind doppelt
    again = _transfer(editor_client, aid, source["id"], project_id=pid, rules_run_id=rules["id"]).json()
    assert again["constraints_created"] == 0 and again["dt_rows_added"] == 0 and again["dt_rows_skipped"] == 2
    traces = editor_client.get(f"/api/projects/{pid}/ai-traces").json()
    assert {t["element_type"] for t in traces} == {"category", "value", "constraint", "dt_rule"}
    con = next(t for t in traces if t["element_type"] == "constraint" and t["element_name"] == "Kein Sperrgut in die EU")
    assert con["run_id"] == rules["id"]
    assert editor_client.get(f"/api/ai/analyses/{aid}/runs/{source['id']}").json()["transfers"][0]["project_id"] == pid


def test_binary_decision_table_keeps_mode(admin_client, editor_client):
    aid, source, rules, _ = _rules_run(admin_client, editor_client)
    s = {(x["kind"], x["name"]): x for x in rules["suggestions"]}
    _set(editor_client, aid, s[("dt_rule", "R1")]["id"], status="accepted")
    pid = editor_client.post("/api/projects", json={"name": "KI Regeln"}).json()["id"]
    cause = editor_client.post(f"/api/projects/{pid}/categories", json={"name": "Alt", "category_type": "cause"}).json()
    db = SessionLocal()
    try:
        db.add(models.DecisionTableState(project_id=pid, effect_mode="binary",
                                         data=json.dumps({"rules": [{"id": 1, "causes": {str(cause["id"]): "Y"},
                                                                     "effects": {}}]})))
        db.commit()
    finally:
        db.close()
    out = _transfer(editor_client, aid, source["id"], project_id=pid, rules_run_id=rules["id"],
                    include_constraints=False).json()
    assert out["dt_rows_added"] == 1 and "effects_binary" in out["warnings"] and out["constraints_created"] == 0
    db = SessionLocal()
    try:
        state = db.get(models.DecisionTableState, pid)
        rows = json.loads(state.data)["rules"]
        assert state.effect_mode == "binary" and len(rows) == 2
        assert rows[0]["causes"][str(cause["id"])] == "Y" and len(rows[0]["causes"]) == 3   # neue Ursachen: "-"
        assert set(rows[0]["causes"].values()) == {"Y", "-"} and "X" in rows[1]["effects"].values()
    finally:
        db.close()


def test_transfer_preconditions_and_rights(admin_client, editor_client):
    pid_ai, aid, run = _values_run(admin_client, editor_client)
    url_run = run["id"]
    r = _transfer(editor_client, aid, url_run, new_project_name="KI Porto")
    assert r.status_code == 422 and r.json()["detail"]["code"] == "no_accepted_values"
    run = _accept_all_except(editor_client, aid, run, rejected=("Welt",))
    assert _transfer(editor_client, aid, url_run).json()["detail"]["code"] == "target_required"
    assert _transfer(editor_client, aid, url_run, project_id=1, new_project_name="X").status_code == 422
    assert _transfer(editor_client, aid, url_run, project_id=999999).json()["detail"]["code"] == "project_not_found"
    assert _transfer(editor_client, aid, url_run, new_project_name="KI Porto", rules_run_id=url_run).json()[
        "detail"]["code"] == "rules_run_invalid"
    # Projekt ohne Freigabe fuer den uebernehmenden Nutzer
    other = _conftest()._make_token_client("transferother", "editor")
    foreign = editor_client.post("/api/projects", json={"name": "KI Fremd"}).json()["id"]
    assert _transfer(other, aid, url_run, project_id=foreign).json()["detail"]["code"] == "project_not_found"
    assert editor_client.get(f"/api/projects/{foreign}/ai-traces").status_code == 200
    assert other.get(f"/api/projects/{foreign}/ai-traces").status_code == 404
    # Nur Lesefreigabe: nicht schreibbar
    db = SessionLocal()
    try:
        from app.models.auth import User
        from app.project_access import grant
        grant(db, foreign, db.query(User).filter(User.username == "transferother").one().id, "viewer")
        db.commit()
    finally:
        db.close()
    assert _transfer(other, aid, url_run, project_id=foreign).json()["detail"]["code"] == "project_forbidden"
    # Archiviertes Projekt
    arch = editor_client.post("/api/projects", json={"name": "KI Archiv"}).json()["id"]
    assert editor_client.post(f"/api/projects/{arch}/archive").status_code in (200, 204)
    assert _transfer(editor_client, aid, url_run, project_id=arch).json()["detail"]["code"] == "project_archived"
    # Name schon vergeben
    assert _transfer(editor_client, aid, url_run, new_project_name="KI Archiv").json()["detail"]["code"] == "project_exists"
    # Leser
    viewer = _conftest()._make_token_client("viewertransfer", "viewer")
    assert _transfer(viewer, aid, url_run, new_project_name="KI Porto").status_code == 403


def test_trace_survives_deleted_analysis_and_element(admin_client, editor_client):
    _, aid, run = _accepted_values_run(admin_client, editor_client)
    pid = _transfer(editor_client, aid, run["id"], new_project_name="KI Porto").json()["project_id"]
    traces = editor_client.get(f"/api/projects/{pid}/ai-traces").json()
    eu = next(t for t in traces if t["element_name"] == "Ziel = EU")
    assert editor_client.delete(f"/api/values/{eu['element_id']}").status_code in (200, 204)
    assert editor_client.delete(f"/api/ai/analyses/{aid}").status_code == 204
    traces = editor_client.get(f"/api/projects/{pid}/ai-traces").json()
    eu = next(t for t in traces if t["id"] == eu["id"])
    assert eu["exists"] is False and eu["element_name"] == "Ziel = EU"
    assert eu["analysis_id"] is None and eu["run_id"] is None and eu["analysis_title"] == "Porto"
    assert eu["source_quote"] == "in die EU"


GROUPED = {"categories": [
    {"name": "Gewicht", "source": "bis 20 kg",
     "values": [{"value": "bis 20 kg", "kind": "valid", "source": "bis 20 kg"},
                {"value": "keine Zahl", "kind": "invalid"}],
     "boundaries": [{"value": "20 kg", "kind": "valid", "source": "bis 20 kg"},
                    {"value": "20,1 kg", "kind": "außerhalb"},
                    {"value": "20 kg", "kind": "invalid"}]},
    {"name": "Ziel", "values": [{"value": "Inland", "kind": "valid", "source": "im Inland"}]},
]}


def test_boundaries_are_a_separate_group_and_transfer_into_own_project(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client, result=GROUPED)
    vals = [x for x in run["suggestions"] if x["kind"] == "value"]
    assert [(v["name"], v["value_group"], v["value_kind"]) for v in vals] == [
        ("bis 20 kg", "ec", "valid"), ("keine Zahl", "ec", "invalid"),
        ("20 kg", "boundary", "valid"), ("20,1 kg", "boundary", "invalid"), ("Inland", "ec", "valid")]
    run = _accept_all_except(editor_client, aid, run)
    assert run["accepted_categories"] == 2 and run["accepted_boundaries"] == 2
    # Aequivalenzklassen-Projekt: ohne Grenzwerte
    ec = _transfer(editor_client, aid, run["id"], new_project_name="KI ÄK").json()
    assert ec["group"] == "ec" and ec["categories_created"] == 2 and ec["values_created"] == 3
    assert _tree(ec["project_id"])["Gewicht"] == {"bis 20 kg": (True, None), "keine Zahl": (False, None)}
    # Grenzwert-Projekt je Kategorie: ausserhalb = nicht erlaubt, Herkunft "boundary"
    cats = {x["name"]: x["id"] for x in run["suggestions"] if x["kind"] == "category"}
    r = _transfer(editor_client, aid, run["id"], new_project_name="KI Grenzen", group="boundary", dry_run=True)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "category_required"
    r = _transfer(editor_client, aid, run["id"], new_project_name="KI Grenzen", group="boundary",
                  category_id=cats["Ziel"], dry_run=True)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "no_accepted_boundaries"
    preview = _transfer(editor_client, aid, run["id"], new_project_name="KI Grenzen", group="boundary",
                        category_id=cats["Gewicht"], dry_run=True).json()
    assert preview["values_created"] == 2 and preview["categories_created"] == 1
    b = _transfer(editor_client, aid, run["id"], new_project_name="KI Grenzen", group="boundary",
                  category_id=cats["Gewicht"], project_group="US-1 Porto",
                  rules_run_id=999999).json()   # Regel-Lauf gilt nur fuer Aequivalenzklassen
    assert _tree(b["project_id"]) == {"Gewicht": {"20 kg": (True, None), "20,1 kg": (False, None)}}
    assert b["project_group"] == "US-1 Porto"
    groups = editor_client.get("/api/project-groups").json()
    assert [g["project_ids"] for g in groups if g["name"] == "US-1 Porto"] == [[b["project_id"]]]
    traces = editor_client.get(f"/api/projects/{b['project_id']}/ai-traces").json()
    assert {t["note"] for t in traces if t["element_type"] == "value"} == {"boundary"}


def test_value_group_can_be_changed_and_rules_use_only_equivalence_classes(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client, result=GROUPED)
    s = {(x["name"], x["value_group"]): x for x in run["suggestions"] if x["kind"] == "value"}
    out = _set(editor_client, aid, s[("keine Zahl", "ec")]["id"], value_group="boundary")
    moved = next(x for x in out["suggestions"] if x["name"] == "keine Zahl")
    assert moved["value_group"] == "boundary" and moved["edited"] is True
    run = _accept_all_except(editor_client, aid, out)
    r = _transfer(editor_client, aid, run["id"], new_project_name="KI ÄK", dry_run=True).json()
    assert r["values_created"] == 2          # bis 20 kg, Inland
    # ohne angenommene Grenzwerte gibt es nichts zu uebernehmen
    for x in run["suggestions"]:
        if x.get("value_group") == "boundary":
            run = _set(editor_client, aid, x["id"], status="rejected")
    gewicht = next(x["id"] for x in run["suggestions"] if x["kind"] == "category" and x["name"] == "Gewicht")
    r = _transfer(editor_client, aid, run["id"], new_project_name="KI Grenzen", group="boundary", category_id=gewicht)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "no_accepted_boundaries"


def test_accepting_a_category_accepts_its_open_values_and_bulk_review(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client, result=GROUPED)
    s = {(x["kind"], x["name"]): x for x in run["suggestions"]}
    _set(editor_client, aid, s[("value", "keine Zahl")]["id"], status="rejected")
    out = _set(editor_client, aid, s[("category", "Gewicht")]["id"], status="accepted")
    st = {x["name"]: x["status"] for x in out["suggestions"]}
    assert st["bis 20 kg"] == st["20 kg"] == st["20,1 kg"] == "accepted"
    assert st["keine Zahl"] == "rejected" and st["Inland"] == "open"     # Abgelehntes bleibt, andere Kategorie unberuehrt
    url = f"/api/ai/analyses/{aid}/runs/{run['id']}/suggestions/review"
    out = editor_client.post(url, json={"status": "accepted", "only_open": True}).json()
    assert {x["name"]: x["status"] for x in out["suggestions"]}["keine Zahl"] == "rejected"
    assert all(x["status"] == "accepted" for x in out["suggestions"] if x["name"] != "keine Zahl")
    out = editor_client.post(url, json={"status": "rejected", "ids": [s[("category", "Ziel")]["id"]]}).json()
    assert {x["name"]: x["status"] for x in out["suggestions"]}["Inland"] == "rejected"   # Kaskade nach unten
    out = editor_client.post(url, json={"status": "open"}).json()
    assert {x["status"] for x in out["suggestions"]} == {"open"}
    assert editor_client.post(url, json={"status": "accepted"}).json()["accepted_categories"] == 2
    viewer = _conftest()._make_token_client("reviewviewer", "viewer")
    assert viewer.post(url, json={"status": "accepted"}).status_code == 403
