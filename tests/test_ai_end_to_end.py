"""KI-Anforderungs-Analyse von Anfang bis Ende in einem Durchgang.

Mehrere Anforderungen gemeinsam analysieren -> Vorschlaege pruefen -> Regeln ableiten -> Uebernahme in die drei
Projektarten (Aequivalenzklassen mit Constraints, Grenzwerte je Kategorie, Entscheidungstabelle) in einer
Projektgruppe -> wiederholte Uebernahme ohne Duplikate -> Testfaelle erzeugen und exportieren -> Herkunft.

Es wird keine echte KI angesprochen: Der HTTP-Transport der Anbieter-Schicht ist ersetzt (siehe test_ai_rules).
"""
import csv
import io
import json

import pytest

from app import models
from app.database import SessionLocal
from app.models.ai import AiTrace
from app.models.decision_table_constraint import DecisionTableConstraint

from test_ai_rules import ScriptedAi, _clean, _provider  # noqa: F401

GROUP = "E2E Porto"
EC, GEWICHT, DAUER, DT = "E2E Porto ÄK", "E2E Porto Gewicht", "E2E Porto Lieferdauer", "E2E Porto ET"
NAMES = (EC, GEWICHT, DAUER, DT)

TEXT = """# Story
Als Kunde möchte ich das Porto für mein Paket sehen, damit ich die Versandart wählen kann.

# Akzeptanzkriterien
Pakete bis 2 kg kosten im Inland 4,99 EUR. Pakete bis 20 kg kosten im Inland 6,99 EUR.
Jedes Paket in die EU kostet 13,99 EUR. Pakete über 20 kg werden nicht angenommen.
Express gibt es nur im Inland.

# Lieferzeiten
Die Lieferdauer beträgt 1 bis 3 Tage."""

VALUES = {
    "categories": [
        {"name": "Gewicht", "source": "Pakete bis 2 kg", "values": [
            {"value": "bis 2 kg", "kind": "valid", "source": "Pakete bis 2 kg"},
            {"value": "2 bis 20 kg", "kind": "valid", "source": "Pakete bis 20 kg"},
            {"value": "über 20 kg", "kind": "invalid", "source": "Pakete über 20 kg werden nicht angenommen"}],
         "boundaries": [
            {"value": "0 kg", "kind": "invalid"},
            {"value": "0,01 kg", "kind": "valid"},
            {"value": "2 kg", "kind": "valid", "source": "bis 2 kg"},
            {"value": "2,01 kg", "kind": "valid"},
            {"value": "20 kg", "kind": "valid", "source": "bis 20 kg"},
            {"value": "20,01 kg", "kind": "invalid"}]},
        {"name": "Ziel", "values": [{"value": "Inland", "kind": "valid", "source": "im Inland"},
                                    {"value": "EU", "kind": "valid", "source": "in die EU"}]},
        {"name": "Versandart", "values": [{"value": "Standard", "kind": "valid"},
                                          {"value": "Express", "kind": "valid", "source": "Express"}]},
        {"name": "Lieferdauer", "source": "Lieferdauer", "values": [
            {"value": "1 bis 3 Tage", "kind": "valid", "source": "1 bis 3 Tage"}],
         "boundaries": [
            {"value": "0 Tage", "kind": "invalid"},
            {"value": "1 Tag", "kind": "valid"},
            {"value": "3 Tage", "kind": "valid"},
            {"value": "4 Tage", "kind": "invalid"}]},
    ],
    "questions": ["Gilt Express auch für schwere Pakete?"],
}

RULES = {
    "constraints": [
        {"name": "Express nur im Inland", "kind": "forbid", "source": "Express gibt es nur im Inland",
         "if": [{"category": "Versandart", "values": ["Express"]}, {"category": "Ziel", "values": ["EU"]}]},
    ],
    "decision_table": {
        "causes": [{"name": "Paket bis 2 kg", "source": "Pakete bis 2 kg"},
                   {"name": "Ziel Inland", "source": "im Inland"}],
        "effects": ["Preis 4,99 EUR", "Preis 6,99 EUR", "Preis 13,99 EUR"],
        "constraints": [{"type": "M", "from": "Preis 13,99 EUR", "to": "Preis 4,99 EUR"}],
        "rules": [
            {"causes": {"Paket bis 2 kg": "ja", "Ziel Inland": "ja"}, "effects": {"Preis 4,99 EUR": "X"},
             "source": "Pakete bis 2 kg kosten im Inland 4,99 EUR"},
            {"causes": {"Paket bis 2 kg": "nein", "Ziel Inland": "ja"}, "effects": {"Preis 6,99 EUR": "X"}},
            {"causes": {"Paket bis 2 kg": "-", "Ziel Inland": "nein"}, "effects": {"Preis 13,99 EUR": "X"},
             "source": "Jedes Paket in die EU kostet 13,99 EUR"},
        ],
    },
    "questions": [],
}


@pytest.fixture(autouse=True)
def _projects():
    def purge():
        db = SessionLocal()
        try:
            db.query(AiTrace).delete()
            ids = [p.id for p in db.query(models.Project).filter(models.Project.name.in_(NAMES))]
            db.query(DecisionTableConstraint).filter(DecisionTableConstraint.project_id.in_(ids)).delete()
            for p in db.query(models.Project).filter(models.Project.name.in_(NAMES)):
                db.delete(p)
            db.query(models.ProjectGroup).filter(models.ProjectGroup.name == GROUP).delete()
            db.commit()
        finally:
            db.close()
    purge()
    yield
    purge()


def _ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json()


def _generate(client, pid, strategy):
    out = _ok(client.post(f"/api/projects/{pid}/generate", json={"strategy": strategy, "apply_rules": True}))
    assert out["warnings"] == []
    tcs = _ok(client.get(f"/api/generations/{out['generation_id']}/testcases"))["testcases"]
    return out["generation_id"], [tc["assignments"] for tc in tcs]


def _exports_work(client, gid):
    xlsx = client.get(f"/api/generations/{gid}/export/xlsx")
    assert xlsx.status_code == 200 and xlsx.content[:2] == b"PK"           # gueltige Excel-Datei (ZIP)
    text = client.get(f"/api/generations/{gid}/export/csv?lang=de").content.decode("utf-8-sig")
    return [r for r in csv.reader(io.StringIO(text), delimiter=";") if r and not r[0].startswith("sep=")]


def test_requirement_to_three_project_kinds_with_testcases_and_export(admin_client, editor_client):
    ed = editor_client
    provider = _provider(admin_client)

    # 1. Mehrere Anforderungen gemeinsam analysieren
    aid = _ok(ed.post("/api/ai/analyses", json={"title": "Porto"}), 201)["id"]
    _ok(ed.post(f"/api/ai/analyses/{aid}/import/text", json={"text": TEXT, "mode": "auto"}))
    reqs = {r["title"]: r["id"] for r in _ok(ed.get(f"/api/ai/analyses/{aid}"))["requirements"]}
    assert {"Story", "Akzeptanzkriterien", "Lieferzeiten"} <= set(reqs)
    ScriptedAi(["ENTWURF", "KRITIK", json.dumps(VALUES, ensure_ascii=False)])
    started = _ok(ed.post(f"/api/ai/analyses/{aid}/runs", json={
        "requirement_ids": [reqs["Story"], reqs["Akzeptanzkriterien"], reqs["Lieferzeiten"]],
        "provider_id": provider}), 202)
    run = _ok(ed.get(f"/api/ai/analyses/{aid}/runs/{started['id']}"))
    assert run["status"] == "done" and run["requirement_title"] == "Story + Akzeptanzkriterien + Lieferzeiten"
    assert [s["role"] for s in run["steps"]] == ["analyst", "critic", "merger"]
    assert run["questions"] == ["Gilt Express auch für schwere Pakete?"]
    # Belegstellen zeigen auf den Text aller ausgewaehlten Anforderungen
    vals = {(s["name"], s["value_group"]): s for s in run["suggestions"] if s["kind"] == "value"}
    for key in (("über 20 kg", "ec"), ("1 bis 3 Tage", "ec"), ("2 kg", "boundary")):
        s = vals[key]
        assert run["input_text"][s["quote_start"]:s["quote_end"]] == s["source_quote"]
    assert vals[("0 kg", "boundary")]["quote_start"] is None
    assert len([k for k in vals if k[1] == "ec"]) == 8 and len([k for k in vals if k[1] == "boundary"]) == 10

    # 2. Pruefen: alles annehmen, eine Grenze ablehnen
    url = f"/api/ai/analyses/{aid}/runs/{run['id']}/suggestions/review"
    run = _ok(ed.post(url, json={"status": "accepted"}))
    run = _ok(ed.put(f"/api/ai/analyses/{aid}/suggestions/{vals[('0 Tage', 'boundary')]['id']}",
                     json={"status": "rejected"}))
    assert run["accepted_categories"] == 4 and run["accepted_boundaries"] == 9

    # 3. Regeln ableiten (nur auf angenommenen Werten) und pruefen
    fake = ScriptedAi(["RE", "RK", json.dumps(RULES, ensure_ascii=False)])
    rules_id = _ok(ed.post(f"/api/ai/analyses/{aid}/runs/{run['id']}/rules", json={"provider_id": provider}), 202)["id"]
    assert "- Versandart: Standard (gültig) | Express (gültig)" in fake.prompts[0]
    assert "0,01 kg" not in fake.prompts[0]                                 # Grenzwerte gehen nicht in die Regeln
    rules = _ok(ed.get(f"/api/ai/analyses/{aid}/runs/{rules_id}"))
    kinds = sorted(s["kind"] for s in rules["suggestions"])
    assert kinds.count("constraint") == 1 and kinds.count("dt_role") == 5
    assert kinds.count("dt_rule") == 3 and kinds.count("dt_constraint") == 1
    rules = _ok(ed.post(f"/api/ai/analyses/{aid}/runs/{rules_id}/suggestions/review",
                        json={"status": "accepted", "kinds": ["constraint", "dt_rule", "dt_constraint"]}))
    assert {s["status"] for s in rules["suggestions"]} == {"accepted"}      # Kaskade nimmt Rollen mit

    # 4. Uebernahme in die drei Projektarten, alle in einer Projektgruppe
    tr = f"/api/ai/analyses/{aid}/runs/{run['id']}/transfer"
    cats = {s["name"]: s["id"] for s in run["suggestions"] if s["kind"] == "category"}
    preview = _ok(ed.post(tr, json={"new_project_name": EC, "rules_run_id": rules_id, "dry_run": True}))
    assert preview["dry_run"] is True and preview["categories_created"] == 4
    ec = _ok(ed.post(tr, json={"new_project_name": EC, "rules_run_id": rules_id, "project_group": GROUP}))
    assert ec["values_created"] == 8 and ec["constraints_created"] == 1 and ec["warnings"] == []
    gew = _ok(ed.post(tr, json={"new_project_name": GEWICHT, "group": "boundary", "category_id": cats["Gewicht"],
                                "project_group": GROUP}))
    dauer = _ok(ed.post(tr, json={"new_project_name": DAUER, "group": "boundary", "category_id": cats["Lieferdauer"],
                                  "project_group": GROUP}))
    assert gew["values_created"] == 6 and dauer["values_created"] == 3
    dt = _ok(ed.post(tr, json={"new_project_name": DT, "group": "dt", "rules_run_id": rules_id,
                               "project_group": GROUP}))
    assert dt["categories_created"] == 5 and dt["dt_rows_added"] == 3 and dt["dt_constraints_created"] == 1
    pids = {EC: ec["project_id"], GEWICHT: gew["project_id"], DAUER: dauer["project_id"], DT: dt["project_id"]}
    group = next(g for g in _ok(ed.get("/api/project-groups")) if g["name"] == GROUP)
    assert sorted(group["project_ids"]) == sorted(pids.values())
    transfers = _ok(ed.get(f"/api/ai/analyses/{aid}/runs/{run['id']}"))["transfers"]
    assert {t["project_name"] for t in transfers} == set(NAMES)

    # 5. Wiederholte Uebernahme in dieselben Projekte erzeugt nichts doppelt
    traces_before = {n: len(_ok(ed.get(f"/api/projects/{p}/ai-traces"))) for n, p in pids.items()}
    again = [
        _ok(ed.post(tr, json={"project_id": pids[EC], "rules_run_id": rules_id})),
        _ok(ed.post(tr, json={"project_id": pids[GEWICHT], "group": "boundary", "category_id": cats["Gewicht"]})),
        _ok(ed.post(tr, json={"project_id": pids[DAUER], "group": "boundary", "category_id": cats["Lieferdauer"]})),
        _ok(ed.post(tr, json={"project_id": pids[DT], "group": "dt", "rules_run_id": rules_id})),
    ]
    for out in again:
        assert out["categories_created"] == out["values_created"] == 0
        assert out.get("constraints_created", 0) == out.get("dt_constraints_created", 0) == 0
        assert out.get("dt_rows_added", 0) == 0
    assert again[1]["values_reused"] == 6 and again[3]["dt_rows_skipped"] == 3
    assert {n: len(_ok(ed.get(f"/api/projects/{p}/ai-traces"))) for n, p in pids.items()} == traces_before

    # 6. Testfaelle erzeugen und exportieren
    # 6a. Aequivalenzklassen: Each Choice deckt jeden gueltigen Wert ab, Pairwise haelt den Constraint ein
    gid, tcs = _generate(ed, pids[EC], "each")
    for cat, values in {"Gewicht": {"bis 2 kg", "2 bis 20 kg"}, "Ziel": {"Inland", "EU"},
                        "Versandart": {"Standard", "Express"}, "Lieferdauer": {"1 bis 3 Tage"}}.items():
        assert values <= {tc[cat] for tc in tcs}, cat
    gid, tcs = _generate(ed, pids[EC], "pairwise")
    assert tcs and not any(tc["Versandart"] == "Express" and tc["Ziel"] == "EU" for tc in tcs)
    rows = _exports_work(ed, gid)
    assert {"Gewicht", "Ziel", "Versandart", "Lieferdauer"} <= set(rows[0])
    # 6b. Grenzwerte: jeder gueltige Grenzwert wird ein Testfall
    gid, tcs = _generate(ed, pids[GEWICHT], "each")
    assert {"0,01 kg", "2 kg", "2,01 kg", "20 kg"} <= {tc["Gewicht"] for tc in tcs}
    _exports_work(ed, gid)
    gid, tcs = _generate(ed, pids[DAUER], "each")
    assert {"1 Tag", "3 Tage"} <= {tc["Lieferdauer"] for tc in tcs} and "0 Tage" not in {tc["Lieferdauer"] for tc in tcs}
    _exports_work(ed, gid)
    # 6c. Entscheidungstabelle: ein Testfall je Regelzeile mit erwartetem Ergebnis
    state = _ok(ed.get(f"/api/decision-table/state/{pids[DT]}"))
    assert state["stale"] is False
    out = _ok(ed.post(f"/api/decision-table/testcases/{pids[DT]}", headers={"Accept-Language": "de"}))
    assert out["count"] == 3
    tcs = [tc["assignments"] for tc in
           _ok(ed.get(f"/api/generations/{out['generation_id']}/testcases"))["testcases"]]
    assert [(tc["Paket bis 2 kg"], tc["Ziel Inland"]) for tc in tcs] == [("ja", "ja"), ("nein", "ja"),
                                                                         ("beliebig", "nein")]
    assert [next(k for k in ("Preis 4,99 EUR", "Preis 6,99 EUR", "Preis 13,99 EUR") if tc[k] == "ja")
            for tc in tcs] == ["Preis 4,99 EUR", "Preis 6,99 EUR", "Preis 13,99 EUR"]
    _exports_work(ed, out["generation_id"])
    assert ed.get(f"/api/decision-table/export/{pids[DT]}/xlsx").status_code == 200
    graph_cons = _ok(ed.get(f"/api/decision-table/constraints/{pids[DT]}"))
    assert [c["type"] for c in graph_cons] == ["M"]

    # 7. Herkunft: jedes Projekt kennt Anforderung, Zitat und Lauf
    traces = _ok(ed.get(f"/api/projects/{pids[EC]}/ai-traces"))
    over = next(t for t in traces if t["element_name"] == "Gewicht = über 20 kg")
    assert over["source_quote"] == "Pakete über 20 kg werden nicht angenommen" and over["run_id"] == run["id"]
    con = next(t for t in traces if t["element_type"] == "constraint")
    assert con["element_name"] == "Express nur im Inland" and con["run_id"] == rules_id
    assert {t["note"] for t in _ok(ed.get(f"/api/projects/{pids[GEWICHT]}/ai-traces"))
            if t["element_type"] == "value"} == {"boundary"}
    dt_traces = _ok(ed.get(f"/api/projects/{pids[DT]}/ai-traces"))
    assert {t["element_type"] for t in dt_traces} == {"category", "dt_rule", "dt_constraint"}
    assert all(t["analysis_id"] == aid and t["exists"] for t in traces + dt_traces)
