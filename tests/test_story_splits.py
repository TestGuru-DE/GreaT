"""Story-Splitting (Kette "split"): Zerlegungen anlegen, Lauf im Hintergrund, Ergebnisbaum.

Es wird keine echte KI angesprochen: Der HTTP-Transport der Anbieter-Schicht ist ersetzt.
"""
import json

import pytest

from app.ai import prompts as ai_prompts
from app.ai import providers as prov
from app.database import SessionLocal
from app.models.ai import AiAnalysis
from app.models.review import StorySplit, StorySplitNode, StorySplitRun
from app.review import split_run, splitting

from test_ai_runs import ScriptedAi, _analysis, _provider
from test_review_ai import _clean, _review, viewer_client_review  # noqa: F401  (Fixtures)

BASE = "/api/reviews/splits"
STORY = ("Als Kundin möchte ich meine Bestellungen verwalten, damit ich den Überblick behalte. "
         "Ich kann sie anlegen, ändern, stornieren und per E-Mail oder App bestätigen.")

FINAL = {
    "assessment": {"ratings": {"small": 1, "testable": "2", "erfunden": 4, "valuable": 9}, "split": "ja",
                   "reason": "Zu groß für eine Iteration."},
    "stories": [
        {"ref": "S1", "parent": "", "title": "Bestellung anlegen", "text": "Als Kundin möchte ich …",
         "pattern": "operations", "rationale": "CRUD trennt sauber.", "ratings": {"small": 4},
         "depends_on": []},
        {"ref": "S2", "parent": "", "title": "Bestellung ändern", "text": "…", "pattern": "Operations",
         "ratings": {}, "depends_on": ["S1", "S2", "S9"]},
        {"ref": "S2a", "parent": "S2", "title": "Menge ändern", "text": "…", "pattern": "data"},
        {"ref": "S2a1", "parent": "S2a", "title": "Zu tief", "text": "…", "pattern": "erfunden"},
        {"ref": "S1", "parent": "S1", "title": "Doppelte Kennung", "text": "…"},
        {"ref": "X", "parent": "Y", "title": "Ring X"},
        {"ref": "Y", "parent": "X", "title": "Ring Y"},
        {"ref": "S5", "parent": "unbekannt", "title": "", "text": "Bestätigung per App"},
        {"ref": "S6", "title": "", "text": ""},
        "kein Objekt",
    ],
    "summary": "Nach Operationen zerlegt.",
}


@pytest.fixture(autouse=True)
def _clean_splits():
    def purge():
        db = SessionLocal()
        try:
            for model in (StorySplitNode, StorySplitRun, StorySplit, AiAnalysis):
                db.query(model).delete()
            db.commit()
        finally:
            db.close()
    purge()
    yield
    split_run.spawn = split_run._thread_spawn
    split_run._active.clear()
    prov.set_transport(None)
    purge()


@pytest.fixture
def inline():
    split_run.spawn = lambda fn: fn()
    yield


def _replies(final=FINAL):
    return ["Zerlegung …", "1. Ok", json.dumps(final, ensure_ascii=False)]


def _split(client, **over):
    data = {"text": STORY, "language": "de"}
    data.update(over)
    r = client.post(BASE, json=data)
    assert r.status_code == 201, r.text
    return r.json()


def test_patterns_and_placeholders():
    assert splitting.clean_patterns(["Spike", "workflow", "spike", "x"]) == ["spike", "workflow"]
    text = splitting.patterns_text(["spike"], "de")
    assert text.startswith("Vom Nutzer vorgegeben") and text.index("- spike") < text.index("- workflow")
    assert splitting.patterns_text([], "en").startswith("Patterns:")
    invest = splitting.invest_text("en")
    assert "- independent (Independent)" in invest and "necessary" not in invest
    assert splitting.label("rules", "en") == "Business rule variations" and splitting.label("?", "de") == "Sonstiges"
    ai_prompts.validate_chain(ai_prompts.default_chain("split"), "split")
    with pytest.raises(ai_prompts.ChainInvalid) as exc:
        ai_prompts.validate_chain(ai_prompts.default_chain("review"), "split")     # ohne {muster}
    assert exc.value.reason == "no_patterns"


def test_run_builds_tree(admin_client, inline):
    pid = _provider(admin_client)
    ai = ScriptedAi(_replies())
    s = _split(admin_client, patterns=["operations", "data"], title="  Bestellungen  ")
    assert s["title"] == "Bestellungen" and s["patterns"] == ["operations", "data"] and s["source_kind"] == "text"
    r = admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid})
    assert r.status_code == 202, r.text
    # Prompts: Story, vorgegebene Muster zuerst, INVEST
    assert STORY in ai.prompts[0] and "Vom Nutzer vorgegeben" in ai.prompts[0] and "- small (Klein)" in ai.prompts[0]
    run = admin_client.get(f"{BASE}/{s['id']}/runs/{r.json()['id']}").json()
    assert run["status"] == "done" and run["steps_done"] == 3 and run["chain_changed"] is False
    assert run["ratings"] == {"small": 1, "testable": 2, "valuable": 5}
    assert run["split_needed"] is True and run["assessment"] == "Zu groß für eine Iteration."
    assert run["summary"] == "Nach Operationen zerlegt." and run["patterns"] == ["operations", "data"]
    nodes = {n["title"]: n for n in run["nodes"]}
    assert set(nodes) == {"Bestellung anlegen", "Bestellung ändern", "Menge ändern", "Zu tief", "Doppelte Kennung",
                          "Ring X", "Ring Y", "Bestätigung per App"}
    level1 = [n["title"] for n in run["nodes"] if n["parent_id"] is None]
    assert level1 == ["Bestellung anlegen", "Bestellung ändern", "Ring X", "Bestätigung per App"]
    assert nodes["Ring Y"]["parent_id"] == nodes["Ring X"]["id"]       # Ring aufgeloest
    s2 = nodes["Bestellung ändern"]
    assert nodes["Menge ändern"]["parent_id"] == s2["id"]
    assert nodes["Zu tief"]["parent_id"] == s2["id"]                # dritte Ebene haengt an Ebene 1
    assert nodes["Doppelte Kennung"]["ref"] != "S1"                  # Kennung eindeutig gemacht
    assert nodes["Doppelte Kennung"]["parent_id"] == nodes["Bestellung anlegen"]["id"]
    assert s2["pattern"] == "operations" and nodes["Zu tief"]["pattern"] == "other"
    assert s2["depends_on"] == [nodes["Bestellung anlegen"]["id"]]  # ohne sich selbst und Unbekannte
    assert nodes["Bestellung anlegen"]["ratings"] == {"small": 4} and nodes["Bestellung anlegen"]["origin"] == "ai"
    assert {n["status"] for n in run["nodes"]} == {"open"}
    # Liste zeigt den juengsten Lauf
    listed = admin_client.get(BASE).json()
    assert listed[0]["last_run"]["part_count"] == 8 and listed[0]["last_run"]["open_count"] == 8
    assert listed[0]["running"] is False


def test_no_split_needed(admin_client, inline):
    pid = _provider(admin_client)
    ScriptedAi(_replies({"assessment": {"ratings": {"small": 5}, "split": False, "reason": "Passt."}, "stories": []}))
    s = _split(admin_client, text="Als Kundin möchte ich mich abmelden.")
    run_id = admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).json()["id"]
    run = admin_client.get(f"{BASE}/{s['id']}/runs/{run_id}").json()
    assert run["split_needed"] is False and run["nodes"] == [] and run["summary"] is None


def test_create_from_review_item_and_requirement(admin_client):
    rid, items = _review(admin_client)
    s = _split(admin_client, text="", language=None, review_item_id=items[0])
    assert s["source_kind"] == "review_item" and s["source_review_id"] == rid and s["source_item_id"] == items[0]
    assert s["source_label"] == "Shop" and s["text"].startswith("Als Kundin") and s["language"] == "de"
    aid, req = _analysis(admin_client, text="As a customer I want to pay by invoice.", language="en")
    s = _split(admin_client, text="", language=None, requirement_id=req)
    assert s["source_kind"] == "requirement" and s["source_analysis_id"] == aid and s["source_requirement_id"] == req
    assert s["title"] == "Story 1" and s["language"] == "en" and s["source_label"] == "Porto"
    # Fehler
    r = admin_client.post(BASE, json={"review_item_id": items[0], "requirement_id": req})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "split_source_ambiguous"
    assert admin_client.post(BASE, json={"review_item_id": 999999}).json()["detail"]["code"] == "review_item_not_found"
    assert admin_client.post(BASE, json={"requirement_id": 999999}).json()["detail"]["code"] == "requirement_not_found"
    r = admin_client.post(BASE, json={"text": "   "})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "requirement_empty"
    r = admin_client.post(BASE, json={"text": STORY, "patterns": ["workflow", "erfunden"]})
    assert r.status_code == 422 and r.json()["detail"] == {"code": "split_pattern_unknown", "detail": "erfunden"}
    assert admin_client.post(BASE, json={"text": STORY, "title": "a\x07b"}).status_code == 422


def test_update_and_delete(admin_client, inline):
    pid = _provider(admin_client)
    ScriptedAi(_replies())
    s = _split(admin_client)
    out = admin_client.put(f"{BASE}/{s['id']}", json={"title": "", "text": "Neu\nzweite Zeile", "language": "en",
                                                    "patterns": ["spike"]}).json()
    assert out["title"] == "Neu" and out["language"] == "en" and out["patterns"] == ["spike"]
    assert admin_client.put(f"{BASE}/{s['id']}", json={"text": " "}).status_code == 422
    run_id = admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).json()["id"]
    assert admin_client.get(f"{BASE}/{s['id']}").json()["runs"][0]["language"] == "en"
    assert admin_client.delete(f"{BASE}/{s['id']}/runs/{run_id}").status_code == 204
    assert admin_client.get(f"{BASE}/{s['id']}/runs/{run_id}").status_code == 404
    admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid})
    assert admin_client.delete(f"{BASE}/{s['id']}").status_code == 204
    assert admin_client.get(f"{BASE}/{s['id']}").json()["detail"]["code"] == "split_not_found"
    db = SessionLocal()
    try:
        assert db.query(StorySplitNode).count() == 0 and db.query(StorySplitRun).count() == 0
    finally:
        db.close()


def test_failed_running_and_interrupted(admin_client, inline):
    pid = _provider(admin_client)
    ScriptedAi(_replies(), fail_at=1)
    s = _split(admin_client)
    run_id = admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).json()["id"]
    run = admin_client.get(f"{BASE}/{s['id']}/runs/{run_id}").json()
    assert run["status"] == "failed" and run["failed_step"] == 1 and run["nodes"] == []
    cloud = _provider(admin_client, name="Cloud", kind="openai", base_url=None, api_key="sk-test")
    r = admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": cloud})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "privacy_ack_required"
    # laeuft: zweiter Start, Aendern und Loeschen gesperrt
    split_run.spawn = lambda fn: None
    run_id = admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).json()["id"]
    assert admin_client.get(f"{BASE}/{s['id']}").json()["running"] is True
    assert admin_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).status_code == 409
    assert admin_client.put(f"{BASE}/{s['id']}", json={"title": "x"}).status_code == 409
    assert admin_client.delete(f"{BASE}/{s['id']}/runs/{run_id}").status_code == 409
    assert admin_client.delete(f"{BASE}/{s['id']}").status_code == 409
    # ohne Thread (z. B. nach Neustart) gilt der Lauf als abgebrochen
    split_run._active.clear()
    assert admin_client.get(f"{BASE}/{s['id']}/runs/{run_id}").json()["error_code"] == "interrupted"
    assert admin_client.delete(f"{BASE}/{s['id']}").status_code == 204


def test_permissions(admin_client, editor_client, viewer_client_review, inline):  # noqa: F811
    pid = _provider(admin_client)
    ScriptedAi(_replies())
    s = _split(editor_client)
    run_id = editor_client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).json()["id"]
    assert viewer_client_review.get(BASE).status_code == 200
    assert viewer_client_review.get(f"{BASE}/{s['id']}/runs/{run_id}").status_code == 200
    assert viewer_client_review.post(BASE, json={"text": STORY}).status_code == 403
    assert viewer_client_review.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).status_code == 403
    assert viewer_client_review.delete(f"{BASE}/{s['id']}").status_code == 403
    assert admin_client.get(f"{BASE}/{s['id']}/runs/999999").status_code == 404


def test_chain_settings_and_trial(admin_client):
    out = admin_client.get("/api/ai/chain", params={"chain": "split"}).json()
    assert out["is_default"] is True and "{muster}" in out["steps"][0]["prompt_de"]
    assert {"muster", "invest"} <= set(out["placeholders"])
    steps = [{**x, "prompt_de": x["prompt_de"].replace("{muster}", ""), "prompt_en": x["prompt_en"].replace("{muster}", "")}
             for x in out["steps"]]
    r = admin_client.put("/api/ai/chain", params={"chain": "split"}, json={"steps": steps})
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "no_patterns"
    pid = _provider(admin_client)
    ai = ScriptedAi(_replies())
    r = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": STORY, "chain": "split"})
    assert r.json()["ok"] is True and "- workflow (Workflow-Schritte)" in ai.prompts[0]
    assert r.json()["result"]["assessment"]["split"] == "ja"


def _done(client, pid):
    ScriptedAi(_replies())
    s = _split(client)
    run_id = client.post(f"{BASE}/{s['id']}/runs", json={"provider_id": pid}).json()["id"]
    run = client.get(f"{BASE}/{s['id']}/runs/{run_id}").json()
    return s["id"], run_id, {n["title"]: n for n in run["nodes"]}


def test_review_and_edit_nodes(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    sid, run_id, nodes = _done(admin_client, pid)
    a, b = nodes["Bestellung anlegen"], nodes["Bestellung ändern"]
    out = editor_client.put(f"{BASE}/{sid}/nodes/{a['id']}",
                            json={"status": "rejected", "reject_reason": "duplicate", "reject_note": " doppelt "}).json()
    x = next(n for n in out["nodes"] if n["id"] == a["id"])
    assert x["status"] == "rejected" and x["reject_reason"] == "duplicate" and x["reject_note"] == "doppelt"
    assert x["reviewed_by_name"] == "editortest" and out["rejected_count"] == 1
    out = editor_client.put(f"{BASE}/{sid}/nodes/{b['id']}",
                            json={"title": " Ändern ", "text": "Neu", "pattern": "rules",
                                  "depends_on": [a["id"], b["id"], 999999, a["id"]]}).json()
    x = next(n for n in out["nodes"] if n["id"] == b["id"])
    assert (x["title"], x["text"], x["pattern"], x["depends_on"]) == ("Ändern", "Neu", "rules", [a["id"]])
    r = editor_client.put(f"{BASE}/{sid}/nodes/{b['id']}", json={"pattern": "erfunden"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "split_pattern_unknown"
    assert editor_client.put(f"{BASE}/{sid}/nodes/{b['id']}", json={"title": " "}).json()["detail"]["code"] == "split_title_empty"
    assert editor_client.put(f"{BASE}/{sid}/nodes/999999", json={"status": "open"}).status_code == 404
    # alle offenen annehmen, abgelehnte bleiben
    out = editor_client.post(f"{BASE}/{sid}/runs/{run_id}/nodes/review", json={"status": "accepted", "only_open": True}).json()
    assert out["open_count"] == 0 and out["rejected_count"] == 1 and out["accepted_count"] == 7
    out = editor_client.put(f"{BASE}/{sid}/nodes/{a['id']}", json={"status": "open"}).json()
    x = next(n for n in out["nodes"] if n["id"] == a["id"])
    assert x["reviewed_by_name"] is None and x["reject_reason"] is None


def test_add_move_and_delete_nodes(admin_client, inline):
    pid = _provider(admin_client)
    sid, run_id, nodes = _done(admin_client, pid)
    a, b, m = nodes["Bestellung anlegen"], nodes["Bestellung ändern"], nodes["Menge ändern"]
    out = admin_client.post(f"{BASE}/{sid}/runs/{run_id}/nodes",
                            json={"parent_id": a["id"], "title": "Adresse prüfen", "pattern": "rules"})
    assert out.status_code == 201, out.text
    u = next(n for n in out.json()["nodes"] if n["title"] == "Adresse prüfen")
    assert u["origin"] == "user" and u["status"] == "accepted" and u["ref"] == f"U{u['id']}" and u["parent_id"] == a["id"]
    r = admin_client.post(f"{BASE}/{sid}/runs/{run_id}/nodes", json={"parent_id": m["id"], "title": "Zu tief"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "split_too_deep"
    # verschieben: kleine Story nach Ebene 1 an den Anfang, Story mit Kindern nicht unter eine andere
    out = admin_client.post(f"{BASE}/{sid}/nodes/{m['id']}/move", json={"parent_id": None, "position": 0}).json()
    level1 = [n["title"] for n in out["nodes"] if n["parent_id"] is None]
    assert level1[0] == "Menge ändern" and [n["position"] for n in out["nodes"] if n["parent_id"] is None] == list(range(len(level1)))
    r = admin_client.post(f"{BASE}/{sid}/nodes/{a['id']}/move", json={"parent_id": b["id"], "position": 0})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "split_too_deep"
    out = admin_client.post(f"{BASE}/{sid}/nodes/{m['id']}/move", json={"parent_id": b["id"], "position": 9}).json()
    kids = [n["title"] for n in out["nodes"] if n["parent_id"] == b["id"]]
    assert kids[-1] == "Menge ändern"
    # loeschen mit Kindern, Abhaengigkeiten darauf entfallen
    out = admin_client.delete(f"{BASE}/{sid}/nodes/{a['id']}").json()
    titles = {n["title"] for n in out["nodes"]}
    assert "Bestellung anlegen" not in titles and "Adresse prüfen" not in titles and "Doppelte Kennung" not in titles
    assert next(n for n in out["nodes"] if n["id"] == b["id"])["depends_on"] == []


def test_nodes_need_done_run_and_writer(admin_client, viewer_client_review, inline):  # noqa: F811
    pid = _provider(admin_client)
    sid, run_id, nodes = _done(admin_client, pid)
    a = nodes["Bestellung anlegen"]
    assert viewer_client_review.put(f"{BASE}/{sid}/nodes/{a['id']}", json={"status": "accepted"}).status_code == 403
    assert viewer_client_review.delete(f"{BASE}/{sid}/nodes/{a['id']}").status_code == 403
    ScriptedAi(_replies(), fail_at=0)
    failed = admin_client.post(f"{BASE}/{sid}/runs", json={"provider_id": pid}).json()["id"]
    r = admin_client.post(f"{BASE}/{sid}/runs/{failed}/nodes", json={"title": "x"})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "run_not_done"
    other = _split(admin_client)["id"]
    assert admin_client.put(f"{BASE}/{other}/nodes/{a['id']}", json={"status": "open"}).status_code == 404


def test_adopt_into_review_and_analysis(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    sid, run_id, nodes = _done(admin_client, pid)
    url = f"{BASE}/{sid}/runs/{run_id}"
    r = editor_client.post(f"{url}/adopt", json={"target": "review"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "split_nothing_accepted"
    s1, s2, s2a = nodes["Bestellung anlegen"], nodes["Bestellung ändern"], nodes["Menge ändern"]
    for n in (s1, s2a):
        editor_client.put(f"{BASE}/{sid}/nodes/{n['id']}", json={"status": "accepted"})
    editor_client.put(f"{BASE}/{sid}/nodes/{s2['id']}", json={"status": "rejected"})
    # neues Review: flach, User Stories, Kennung = Ref; S2a rueckt ohne angenommene S2 hoch
    out = editor_client.post(f"{url}/adopt", json={"target": "review", "title": " Sprint 13 "})
    assert out.status_code == 201, out.text
    res = out.json()
    assert (res["target"], res["title"], res["added"]) == ("review", "Sprint 13", 2)
    review = editor_client.get(f"/api/reviews/sessions/{res['target_id']}").json()
    items = review["items"]
    assert [(x["key"], x["title"], x["item_type"], x["source_kind"]) for x in items] == [
        ("S1", "Bestellung anlegen", "user_story", "split"), ("S2a", "Menge ändern", "user_story", "split")]
    assert items[0]["text"] == "Als Kundin möchte ich …" and review["created_by_name"] == "editortest"
    # bestehendes Review: angehaengt
    again = editor_client.post(f"{url}/adopt", json={"target": "review", "target_id": res["target_id"]}).json()
    assert again["added"] == 2 and again["title"] == "Sprint 13"
    assert len(editor_client.get(f"/api/reviews/sessions/{res['target_id']}").json()["items"]) == 4
    # Analyse: Baum unter einer Gruppe mit dem Titel der Zerlegung
    editor_client.put(f"{BASE}/{sid}/nodes/{s2['id']}", json={"status": "accepted"})
    aid, _ = _analysis(admin_client, "Vorhanden", "de")
    res = editor_client.post(f"{url}/adopt", json={"target": "analysis", "target_id": aid}).json()
    assert res == {"target": "analysis", "target_id": aid, "title": res["title"], "added": 3}
    reqs = {r["title"]: r for r in admin_client.get(f"/api/ai/analyses/{aid}").json()["requirements"]}
    group = next(r for r in reqs.values() if r["source_kind"] == "group")
    assert reqs["Bestellung anlegen"]["parent_id"] == group["id"] == reqs["Bestellung ändern"]["parent_id"]
    assert reqs["Menge ändern"]["parent_id"] == reqs["Bestellung ändern"]["id"]
    assert reqs["Menge ändern"]["key"] == "S2a" and reqs["Menge ändern"]["source_kind"] == "split"
    # neue Analyse; unbekannte Ziele
    new = editor_client.post(f"{url}/adopt", json={"target": "analysis"}).json()
    assert admin_client.get(f"/api/ai/analyses/{new['target_id']}").json()["requirement_count"] == 4
    assert editor_client.post(f"{url}/adopt", json={"target": "review", "target_id": 999999}).status_code == 404
    assert editor_client.post(f"{url}/adopt", json={"target": "analysis", "target_id": 999999}).status_code == 404
    assert editor_client.post(f"{url}/adopt", json={"target": "board"}).status_code == 422


def test_export_formats(admin_client, viewer_client_review, inline):  # noqa: F811
    pid = _provider(admin_client)
    sid, run_id, nodes = _done(admin_client, pid)
    url = f"{BASE}/{sid}/runs/{run_id}"
    s1, s2, s2a = nodes["Bestellung anlegen"], nodes["Bestellung ändern"], nodes["Menge ändern"]
    for n in (s1, s2, s2a):
        admin_client.put(f"{BASE}/{sid}/nodes/{n['id']}", json={"status": "accepted"})
    admin_client.put(f"{BASE}/{sid}/nodes/{s1['id']}", json={"title": "=HYPERLINK(1)"})
    md = viewer_client_review.get(f"{url}/export")
    assert md.status_code == 200 and md.headers["content-type"].startswith("text/markdown")
    assert "story-splitting-" in md.headers["content-disposition"]
    text = md.text
    assert "## Ausgangs-Story" in text and "**Empfehlung: zerlegen**" in text and "INVEST vorher: " in text
    assert "### S2 Bestellung ändern" in text and "#### S2a Menge ändern" in text
    assert "- Hängt ab von: S1" in text and "Muster: Datenvarianten" in text and "Ring X" not in text
    assert "Ring X" in admin_client.get(f"{url}/export", params={"scope": "all"}).text
    raw = admin_client.get(f"{url}/export", params={"format": "csv"}).content
    assert raw.startswith(b"\xef\xbb\xbf")
    rows = raw.decode("utf-8-sig").splitlines()
    assert rows[0] == "Issue Id,Parent Id,Issue Type,Summary,Description,Labels"
    assert rows[1].startswith("E,,Epic,")
    assert any(r.startswith("S1,E,Story,'=HYPERLINK(1)") for r in rows)
    assert any(r.startswith("S2a,S2,Story,Menge ändern") for r in rows)
    data = admin_client.get(f"{url}/export", params={"format": "json"}).json()
    assert data["assessment"]["split"] is True and data["only_accepted"] is True
    assert [x["ref"] for x in data["stories"]] == ["S1", "S2"]
    assert data["stories"][1]["children"][0]["ref"] == "S2a" and data["stories"][1]["depends_on"] == ["S1"]
    assert admin_client.get(f"{url}/export", params={"format": "pdf"}).status_code == 422
