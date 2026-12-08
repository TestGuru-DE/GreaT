"""KI-Analyse einer Anforderung: Lauf starten, Dialog, Vorschlaege mit Belegstellen, Pruefen.

Es wird keine echte KI angesprochen: Der HTTP-Transport der Anbieter-Schicht ist ersetzt.
"""
import json
import time

import httpx
import pytest

from app.ai import analysis_run
from app.ai import providers as prov
from app.database import SessionLocal
from app.models import AppState
from app.models.ai import (AiAgentStep, AiAnalysis, AiCallLog, AiProvider, AiProviderUser, AiRequirement,
                           AiRun, AiSuggestion)

TEXT = "Pakete bis 20 kg kosten 6,99 EUR. Pakete über 20 kg gelten als Sperrgut."

FINAL = {
    "categories": [
        {"name": "Gewicht", "source": "Pakete bis 20 kg", "values": [
            {"value": "0,1 kg", "kind": "valid", "source": "bis 20 kg"},
            {"value": "20 kg", "kind": "Grenzwert", "source": "BIS 20   KG"},
            {"value": "20,1 kg", "kind": "invalid", "source": "über 20 kg gelten als Sperrgut"},
            {"value": "20 kg", "kind": "valid", "source": "doppelt"},
            {"value": "Express", "kind": "valid", "source": "Expresszuschlag 5 EUR"},
        ]},
        {"name": "gewicht", "source": "x", "values": [{"value": "50 kg", "kind": "invalid"}]},
        {"name": "Zielland", "values": ["Deutschland"]},
        {"name": "", "values": []},
        "kein Objekt",
    ],
    "questions": ["Gilt der Preis auch für Express?"],
}


@pytest.fixture(autouse=True)
def _clean():
    def purge():
        db = SessionLocal()
        try:
            for model in (AiSuggestion, AiRun, AiRequirement, AiAnalysis, AiAgentStep, AiCallLog, AiProviderUser,
                          AiProvider):
                db.query(model).delete()
            db.query(AppState).filter(AppState.key.like("ai_limit_%")).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()
    purge()
    yield
    prov.set_transport(None)
    analysis_run.spawn = analysis_run._thread_spawn
    purge()


@pytest.fixture
def inline():
    """Laeufe sofort im selben Thread ausfuehren."""
    analysis_run.spawn = lambda fn: fn()
    yield


class ScriptedAi:
    def __init__(self, replies, fail_at=None, tokens=(10, 5)):
        self.replies, self.fail_at, self.tokens = list(replies), fail_at, tokens
        self.prompts: list[str] = []
        prov.set_transport(httpx.MockTransport(self.handle))

    def handle(self, request):
        body = json.loads(request.content)
        self.prompts.append(body["messages"][-1]["content"])
        if self.fail_at is not None and len(self.prompts) - 1 == self.fail_at:
            return httpx.Response(429, json={"error": "x"})
        text = self.replies[min(len(self.prompts) - 1, len(self.replies) - 1)]
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}],
                                         "usage": {"prompt_tokens": self.tokens[0], "completion_tokens": self.tokens[1]}})


def _provider(client, **over):
    data = {"name": "Lokal", "kind": "openai_compatible", "model": "llama3.1", "base_url": "http://127.0.0.1:1/v1",
            "approved": True, "available_to_all": True}
    data.update(over)
    r = client.post("/api/ai/providers", json=data)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _analysis(client, text=TEXT, language="de"):
    aid = client.post("/api/ai/analyses", json={"title": "Porto", "language": language}).json()["id"]
    client.post(f"/api/ai/analyses/{aid}/import/text", json={"title": "Story 1", "text": text})
    rid = client.get(f"/api/ai/analyses/{aid}").json()["requirements"][0]["id"]
    return aid, rid


def _start(client, aid, rid, pid, **extra):
    return client.post(f"/api/ai/analyses/{aid}/runs", json={"requirement_id": rid, "provider_id": pid, **extra})


# ---------------------------------------------------------------------------
# Belegstellen und Ergebnis
# ---------------------------------------------------------------------------

def test_locate_exact_case_whitespace_and_missing():
    assert analysis_run.locate(TEXT, "bis 20 kg") == (7, 16)
    assert analysis_run.locate(TEXT, "BIS 20 KG") == (7, 16)
    assert analysis_run.locate(TEXT, "„Pakete  bis\n20 kg“") == (0, 16)
    assert analysis_run.locate(TEXT, "Expresszuschlag") is None
    assert analysis_run.locate(TEXT, None) is None and analysis_run.locate(TEXT, "x") is None


MD_TEXT = ("- **Gewicht:** Gesamtgewicht einschließlich Verpackung, angegeben in Kilogramm.\n"
           "maximale Außenmaße von **60 × 40 × 30 cm** für Länge × Breite × Höhe.\n"
           "| Gewichts- und Maßgrenzen exakt erreicht | 2 kg | 60 × 40 × 30 |\n"
           "| Höchstgewicht überschritten | 5,01 kg |\n")


def test_locate_tolerates_markdown_reference_prefix_and_ellipsis():
    loc = analysis_run.locate(MD_TEXT, "Konkretisierung: Gewicht: Gesamtgewicht einschließlich Verpackung")
    assert loc and MD_TEXT[loc[0]:loc[1]].startswith("Gewicht")
    loc = analysis_run.locate(MD_TEXT, "Tarifgrundlage: maximale Außenmaße von 60 x 40 x 30 cm... Länge")
    assert loc and "60 × 40 × 30 cm" in MD_TEXT[loc[0]:loc[1]]
    loc = analysis_run.locate(MD_TEXT, "Beispiel: Gewichts- und Maßgrenzen exakt erreicht: 2 kg.")
    assert loc and MD_TEXT[loc[0]:loc[1]].endswith("2 kg")
    loc = analysis_run.locate(MD_TEXT, "AK7, Beispiel 'Höchstgewicht überschritten'")
    assert loc and MD_TEXT[loc[0]:loc[1]] == "Höchstgewicht überschritten"
    assert analysis_run.locate(MD_TEXT, "AK3: Bitte gib eine gültige Zahl ein") is None


def test_full_run_creates_reviewable_suggestions_with_sources(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)
    fake = ScriptedAi(["ENTWURF", "KRITIK", json.dumps(FINAL, ensure_ascii=False)])
    r = _start(editor_client, aid, rid, pid)
    assert r.status_code == 202, r.text
    run_id = r.json()["id"]
    run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    assert run["status"] == "done", run
    assert run["input_text"] == TEXT and run["requirement_title"] == "Story 1"
    assert [s["role"] for s in run["steps"]] == ["analyst", "critic", "merger"]
    assert run["steps_done"] == run["step_count"] == 3 and run["total_tokens"] == 45
    assert run["questions"] == ["Gilt der Preis auch für Express?"]
    assert TEXT in fake.prompts[0]

    sugg = run["suggestions"]
    cats = [s for s in sugg if s["kind"] == "category"]
    assert [c["name"] for c in cats] == ["Gewicht", "Zielland"]          # gleichnamige zusammengefuehrt
    gewicht = cats[0]
    values = [s for s in sugg if s["parent_id"] == gewicht["id"]]
    # "Grenzwert" im alten Format wird Grenzwert-Gruppe; gleicher Name als Aequivalenzklasse bleibt, Doppel entfernt
    assert [v["name"] for v in values] == ["0,1 kg", "20 kg", "20,1 kg", "20 kg", "Express", "50 kg"]
    assert [v["value_kind"] for v in values] == ["valid", "valid", "invalid", "valid", "valid", "invalid"]
    assert [v["value_group"] for v in values] == ["ec", "boundary", "ec", "ec", "ec", "ec"]
    assert values[1]["quote_start"] == 7 and values[1]["quote_end"] == 16
    express = values[4]
    assert express["quote_start"] is None and express["source_quote"] == "Expresszuschlag 5 EUR"  # Beleg fehlt
    assert all(s["status"] == "open" for s in sugg)
    zielland = [s for s in sugg if s["parent_id"] == cats[1]["id"]]
    assert zielland[0]["name"] == "Deutschland" and zielland[0]["value_kind"] == "valid"

    lst = editor_client.get(f"/api/ai/analyses/{aid}/runs").json()
    assert lst[0]["id"] == run_id and lst[0]["suggestion_count"] == len(sugg)
    db = SessionLocal()
    try:
        assert [l.purpose for l in db.query(AiCallLog)] == ["analysis"] * 3
    finally:
        db.close()


def test_run_uses_language_of_analysis(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client, text="Parcels up to 20 kg", language="en")
    fake = ScriptedAi(["D", "C", json.dumps({"categories": []})])
    _start(editor_client, aid, rid, pid)
    assert "Answer in English" in fake.prompts[0]


def test_run_analyses_group_with_children(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    aid = editor_client.post("/api/ai/analyses", json={"title": "A"}).json()["id"]
    editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={"text": "# Epic\nEinleitung\n## S1\nTeil eins\n## S2\nTeil zwei",
                                                                     "mode": "auto"})
    epic = next(r for r in editor_client.get(f"/api/ai/analyses/{aid}").json()["requirements"] if r["title"] == "Epic")
    ScriptedAi(["D", "C", json.dumps({"categories": []})])
    run_id = _start(editor_client, aid, epic["id"], pid).json()["id"]
    run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    assert run["input_text"] == "Einleitung\n\nS1\nTeil eins\n\nS2\nTeil zwei"


def test_run_over_several_selected_requirements(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    aid = editor_client.post("/api/ai/analyses", json={"title": "A"}).json()["id"]
    editor_client.post(f"/api/ai/analyses/{aid}/import/text", json={
        "text": "# Story\nPorto anzeigen\n# Kriterien\n## AK1\nbis 2 kg\n# Tarife\nbis 5 kg 7 EUR", "mode": "auto"})
    reqs = {r["title"]: r for r in editor_client.get(f"/api/ai/analyses/{aid}").json()["requirements"]}
    ScriptedAi(["D", "C", json.dumps({"categories": []})])
    # AK1 liegt in der ausgewaehlten Gruppe "Kriterien" und geht nur einmal mit; Reihenfolge wie in der Gliederung
    ids = [reqs["Tarife"]["id"], reqs["AK1"]["id"], reqs["Story"]["id"], reqs["Kriterien"]["id"]]
    r = editor_client.post(f"/api/ai/analyses/{aid}/runs", json={"requirement_ids": ids, "provider_id": pid})
    assert r.status_code == 202, r.text
    run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{r.json()['id']}").json()
    assert run["input_text"] == "## Story\nPorto anzeigen\n\n## Kriterien\nAK1\nbis 2 kg\n\n## Tarife\nbis 5 kg 7 EUR"
    assert run["requirement_title"] == "Story + Kriterien + Tarife"
    assert run["requirement_id"] == reqs["Story"]["id"]
    none = editor_client.post(f"/api/ai/analyses/{aid}/runs", json={"requirement_ids": [], "provider_id": pid})
    assert none.status_code == 422 and none.json()["detail"]["code"] == "requirement_missing"


def test_failed_run_keeps_dialog_and_error(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)
    ScriptedAi(["ENTWURF", "K", "X"], fail_at=1)
    run_id = _start(editor_client, aid, rid, pid).json()["id"]
    run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    assert run["status"] == "failed" and run["error_code"] == "rate_limited" and run["failed_step"] == 1
    assert [s["output"] for s in run["steps"]] == ["ENTWURF"] and run["suggestions"] == []


def test_bad_json_fails_run(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)
    ScriptedAi(["E", "K", "kein JSON"])
    run_id = _start(editor_client, aid, rid, pid).json()["id"]
    assert editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()["error_code"] == "bad_json"


def test_analysis_limit_stops_run(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    admin_client.put("/api/ai/settings", json={"per_analysis": 10, "per_month": 0})
    aid, rid = _analysis(editor_client)
    ScriptedAi(["E", "K", "{}"])
    run_id = _start(editor_client, aid, rid, pid).json()["id"]
    run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    assert run["error_code"] == "analysis_limit_reached" and run["failed_step"] == 1


# ---------------------------------------------------------------------------
# Vorbedingungen und Rechte
# ---------------------------------------------------------------------------

def test_cloud_provider_requires_privacy_ack(admin_client, editor_client, inline):
    pid = _provider(admin_client, name="GPT", kind="openai", model="gpt-4o-mini", base_url=None, api_key="sk-1234567890abc")
    aid, rid = _analysis(editor_client)
    r = _start(editor_client, aid, rid, pid)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "privacy_ack_required"
    ScriptedAi(["E", "K", "{}"])
    assert _start(editor_client, aid, rid, pid, privacy_ack=True).status_code == 202


def test_start_preconditions(admin_client, editor_client, inline):
    aid, rid = _analysis(editor_client)
    assert _start(editor_client, aid, rid, 99999).json()["detail"]["code"] == "provider_not_found"
    unapproved = _provider(admin_client, approved=False)
    assert _start(editor_client, aid, rid, unapproved).json()["detail"]["code"] == "provider_not_approved"
    restricted = _provider(admin_client, name="Nur Admin", available_to_all=False, user_ids=[])
    r = _start(editor_client, aid, rid, restricted)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "provider_not_allowed"
    ok = _provider(admin_client, name="Frei")
    editor_client.put(f"/api/ai/analyses/{aid}/requirements/{rid}", json={"title": "Leer", "text": "  "})
    assert _start(editor_client, aid, rid, ok).json()["detail"]["code"] == "requirement_empty"
    other_aid, _ = _analysis(editor_client)
    assert _start(editor_client, other_aid, rid, ok).status_code == 404


def test_viewer_reads_runs_but_cannot_start_or_review(admin_client, editor_client, inline):
    import sys
    conftest = next(m for n, m in list(sys.modules.items()) if n.split(".")[-1] == "conftest"
                    and hasattr(m, "_make_token_client"))
    viewer = conftest._make_token_client("viewerrun", "viewer")
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)
    ScriptedAi(["E", "K", json.dumps(FINAL, ensure_ascii=False)])
    run_id = _start(editor_client, aid, rid, pid).json()["id"]
    run = viewer.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    assert run["status"] == "done"
    assert _start(viewer, aid, rid, pid).status_code == 403
    sid = run["suggestions"][0]["id"]
    assert viewer.put(f"/api/ai/analyses/{aid}/suggestions/{sid}", json={"status": "accepted"}).status_code == 403
    assert viewer.delete(f"/api/ai/analyses/{aid}/runs/{run_id}").status_code == 403


# ---------------------------------------------------------------------------
# Pruefen der Vorschlaege
# ---------------------------------------------------------------------------

def _done_run(admin_client, editor_client):
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)
    ScriptedAi(["E", "K", json.dumps(FINAL, ensure_ascii=False)])
    run_id = _start(editor_client, aid, rid, pid).json()["id"]
    return aid, rid, editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()


def test_review_accept_reject_edit_with_cascade(admin_client, editor_client, inline):
    aid, _, run = _done_run(admin_client, editor_client)
    by_name = {s["name"]: s for s in run["suggestions"]}
    url = f"/api/ai/analyses/{aid}/suggestions/"
    # Wert annehmen nimmt die Kategorie mit an
    out = editor_client.put(url + str(by_name["20 kg"]["id"]), json={"status": "accepted"}).json()
    state = {s["name"]: s["status"] for s in out["suggestions"]}
    assert state["20 kg"] == "accepted" and state["Gewicht"] == "accepted" and state["0,1 kg"] == "open"
    # Bearbeiten markiert den Vorschlag als geaendert
    out = editor_client.put(url + str(by_name["Express"]["id"]), json={"name": "Expressversand", "value_kind": "invalid"}).json()
    express = next(s for s in out["suggestions"] if s["id"] == by_name["Express"]["id"])
    assert express["name"] == "Expressversand" and express["value_kind"] == "invalid" and express["edited"] is True
    # Kategorie ablehnen lehnt alle Werte ab
    out = editor_client.put(url + str(by_name["Gewicht"]["id"]), json={"status": "rejected"}).json()
    assert {s["status"] for s in out["suggestions"] if s["parent_id"] == by_name["Gewicht"]["id"]} == {"rejected"}
    # zurueck auf offen
    out = editor_client.put(url + str(by_name["Zielland"]["id"]), json={"status": "open"}).json()
    assert next(s for s in out["suggestions"] if s["name"] == "Zielland")["status"] == "open"
    r = editor_client.put(url + str(by_name["Zielland"]["id"]), json={"name": "  "})
    assert r.status_code == 422
    assert editor_client.put(url + "999999", json={"status": "accepted"}).status_code == 404


def test_run_survives_requirement_deletion_and_can_be_deleted(admin_client, editor_client, inline):
    aid, rid, run = _done_run(admin_client, editor_client)
    editor_client.delete(f"/api/ai/analyses/{aid}/requirements/{rid}")
    again = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run['id']}").json()
    assert again["requirement_id"] is None and again["input_text"] == TEXT
    assert editor_client.delete(f"/api/ai/analyses/{aid}/runs/{run['id']}").status_code == 204
    assert editor_client.get(f"/api/ai/analyses/{aid}/runs/{run['id']}").status_code == 404
    db = SessionLocal()
    try:
        assert db.query(AiSuggestion).count() == 0
    finally:
        db.close()


def test_deleting_analysis_removes_runs(admin_client, editor_client, inline):
    aid, _, _ = _done_run(admin_client, editor_client)
    assert editor_client.delete(f"/api/ai/analyses/{aid}").status_code == 204
    db = SessionLocal()
    try:
        assert db.query(AiRun).count() == 0 and db.query(AiSuggestion).count() == 0
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Hintergrund-Thread und Abbruch
# ---------------------------------------------------------------------------

def test_run_in_background_thread_and_second_start_blocked(admin_client, editor_client):
    import threading
    gate = threading.Event()
    pid = _provider(admin_client)
    aid, rid = _analysis(editor_client)

    class SlowAi(ScriptedAi):
        def handle(self, request):
            gate.wait(5)
            return super().handle(request)
    SlowAi(["E", "K", json.dumps({"categories": [{"name": "Gewicht", "values": []}]})])
    r = _start(editor_client, aid, rid, pid)
    assert r.status_code == 202 and r.json()["status"] == "running" and r.json()["steps_done"] == 0
    second = _start(editor_client, aid, rid, pid)
    assert second.status_code == 409 and second.json()["detail"]["code"] == "run_already_running"
    assert editor_client.delete(f"/api/ai/analyses/{aid}/runs/{r.json()['id']}").status_code == 409
    gate.set()
    for _ in range(100):
        run = editor_client.get(f"/api/ai/analyses/{aid}/runs/{r.json()['id']}").json()
        if run["status"] != "running":
            break
        time.sleep(0.05)
    assert run["status"] == "done" and run["suggestions"][0]["name"] == "Gewicht"


def test_orphaned_running_run_is_marked_interrupted(editor_client):
    aid, rid = _analysis(editor_client)
    db = SessionLocal()
    try:
        run = AiRun(analysis_id=aid, requirement_id=rid, requirement_title="x", input_text="x", status="running")
        db.add(run)
        db.commit()
        run_id = run.id
    finally:
        db.close()
    data = editor_client.get(f"/api/ai/analyses/{aid}/runs/{run_id}").json()
    assert data["status"] == "failed" and data["error_code"] == "interrupted"
