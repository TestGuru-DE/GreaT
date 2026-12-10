"""KI-Review (Kette "review"): Lauf je Anforderung, Bewertung je Kriterium, Befunde mit Zitat, Pruefung.

Es wird keine echte KI angesprochen: Der HTTP-Transport der Anbieter-Schicht ist ersetzt.
"""
import json

import pytest

from app.ai import prompts as ai_prompts
from app.ai import providers as prov
from app.database import SessionLocal
from app.models import AppState
from app.models.ai import AiAgentStep, AiCallLog, AiProvider, AiProviderUser
from app.models.review import Review, ReviewFinding, ReviewItem, ReviewListEntry, ReviewRun
from app.review import criteria
from app.review import lists as review_lists
from app.review import run as review_run

from test_ai_runs import ScriptedAi, _provider

BASE = "/api/reviews/sessions"
STORY = "Als Kundin möchte ich schnell bezahlen, damit ich Zeit spare."
REQ = "Das System muss die Suche benutzerfreundlich anzeigen."

FINAL = {
    "ratings": {"unambiguous": 2, "verifiable": "3", "testable": 9, "erfunden": 4, "complete": "x"},
    "findings": [
        {"criterion": "unambiguous", "severity": "high", "quote": "schnell bezahlen",
         "issue": "„schnell“ ist nicht messbar.", "suggestion": "Zeit mit Einheit angeben, z. B. 3 s."},
        {"criterion": "complete", "severity": "kritisch", "quote": "steht nicht im Text", "issue": "Fehlerfall fehlt."},
        {"criterion": "Lustig", "severity": "low", "issue": "Sonstiges."},
        {"criterion": "valuable", "severity": "low", "issue": ""},
        "kein Objekt",
    ],
    "list_suggestions": [{"list": "badword", "term": "ehestmöglich", "hint": "Frist nennen"},
                         {"list": "unbekannt", "term": "x"}, {"list": "check", "term": ""}],
    "summary": "Gut lesbar, aber nicht prüfbar.",
}


@pytest.fixture(autouse=True)
def _clean():
    def purge():
        db = SessionLocal()
        try:
            for model in (ReviewFinding, ReviewRun, ReviewItem, Review, AiAgentStep, AiCallLog, AiProviderUser,
                          AiProvider, ReviewListEntry):
                db.query(model).delete()
            review_lists.seed_review_lists(db, force=True)
            db.query(AppState).filter(AppState.key.like("ai_limit_%")).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()
    purge()
    yield
    prov.set_transport(None)
    review_run.spawn = review_run._thread_spawn
    purge()


@pytest.fixture
def inline():
    review_run.spawn = lambda fn: fn()
    yield


def _review(client, texts=(STORY, REQ)):
    rid = client.post(BASE, json={"title": "Shop"}).json()["id"]
    out = client.post(f"{BASE}/{rid}/import/text", json={"text": "\n\n".join(texts), "mode": "paragraphs"}).json()
    return rid, [x["id"] for x in out["review"]["items"]]


def _replies():
    return ["Befunde …", "1. Ok", json.dumps(FINAL, ensure_ascii=False)]


def test_criteria_and_placeholders():
    assert criteria.criteria_for("requirement") == list(criteria.ISO)
    assert criteria.criteria_for("user_story") == list(criteria.ISO) + list(criteria.INVEST)
    assert "testable (Testbar)" in criteria.criteria_text("user_story", "de")
    assert "testable" not in criteria.criteria_text("requirement", "en")
    db = SessionLocal()
    try:
        values = criteria.placeholders(db, STORY, None, "de")      # Typ erkannt: User Story
    finally:
        db.close()
    assert "INVEST" in values["kriterien"]
    assert "„schnell“" in values["badwords"] and "Bad-Word-Liste" in values["badwords"]
    assert values["checkliste"].startswith("- ")


def test_review_chain_rules():
    ai_prompts.validate_chain(ai_prompts.default_chain("review"), "review")
    steps = ai_prompts.default_chain("values")
    with pytest.raises(ai_prompts.ChainInvalid) as exc:
        ai_prompts.validate_chain(steps, "review")              # ohne {kriterien}
    assert exc.value.reason == "no_criteria"


def test_run_stores_ratings_findings_and_list_suggestions(admin_client, inline):
    pid = _provider(admin_client)
    ai = ScriptedAi(_replies())
    rid, items = _review(admin_client)
    r = admin_client.post(f"{BASE}/{rid}/runs", json={"item_ids": [items[0]], "provider_id": pid})
    assert r.status_code == 202, r.text
    run_id = r.json()["runs"][0]["id"]
    # Prompts: Kriterien inkl. INVEST, gefundene Bad-Words, Checkliste
    assert "INVEST" in ai.prompts[0] and "„schnell“" in ai.prompts[0] and STORY in ai.prompts[0]
    run = admin_client.get(f"{BASE}/{rid}/runs/{run_id}").json()
    assert run["status"] == "done" and run["item_type"] == "user_story" and run["steps_done"] == 3
    assert run["ratings"] == {"unambiguous": 2, "verifiable": 3, "testable": 5}
    assert run["rating_avg"] == 3.3
    assert run["summary"] == "Gut lesbar, aber nicht prüfbar."
    assert [(x["list"], x["term"], x["status"]) for x in run["list_suggestions"]] == [("badword", "ehestmöglich", "open")]
    f = run["findings"]
    assert [x["severity"] for x in f] == ["high", "medium", "low"]        # nach Schweregrad sortiert
    assert [x["criterion"] for x in f] == ["unambiguous", "complete", "other"]
    assert STORY[f[0]["quote_start"]:f[0]["quote_end"]] == "schnell bezahlen"
    assert f[1]["quote_start"] is None                                     # Zitat nicht im Text
    assert run["chain_changed"] is False and run["finding_count"] == 3 and run["open_count"] == 3
    # Detail des Reviews zeigt den juengsten Lauf je Anforderung
    detail = admin_client.get(f"{BASE}/{rid}").json()
    assert detail["items"][0]["last_run"]["id"] == run_id and detail["items"][1]["last_run"] is None
    assert detail["running"] is False


def test_all_items_queued_and_processed_in_order(admin_client, inline):
    pid = _provider(admin_client)
    ScriptedAi(_replies())
    rid, items = _review(admin_client)
    runs = admin_client.post(f"{BASE}/{rid}/runs", json={"provider_id": pid}).json()["runs"]
    assert [x["item_id"] for x in runs] == items
    listed = admin_client.get(f"{BASE}/{rid}/runs").json()
    assert {x["status"] for x in listed} == {"done"}
    assert listed[-1]["item_type"] == "user_story" and listed[0]["item_type"] == "requirement"


def test_failed_step_and_interrupted(admin_client, inline):
    pid = _provider(admin_client)
    ScriptedAi(_replies(), fail_at=1)
    rid, items = _review(admin_client)
    run = admin_client.post(f"{BASE}/{rid}/runs", json={"item_ids": [items[1]], "provider_id": pid}).json()["runs"][0]
    out = admin_client.get(f"{BASE}/{rid}/runs/{run['id']}").json()
    assert out["status"] == "failed" and out["failed_step"] == 1 and out["findings"] == []
    # Lauf ohne Thread (z. B. nach Neustart) gilt als abgebrochen
    review_run.spawn = lambda fn: None
    run = admin_client.post(f"{BASE}/{rid}/runs", json={"item_ids": [items[1]], "provider_id": pid}).json()["runs"][0]
    review_run._active.clear()
    assert admin_client.get(f"{BASE}/{rid}/runs/{run['id']}").json()["error_code"] == "interrupted"


def test_start_errors(admin_client):
    pid = _provider(admin_client)
    rid, items = _review(admin_client)
    r = admin_client.post(f"{BASE}/{rid}/runs", json={"item_ids": [999999], "provider_id": pid})
    assert r.status_code == 404 and r.json()["detail"]["code"] == "review_item_not_found"
    cloud = _provider(admin_client, name="Cloud", kind="openai", base_url=None, api_key="sk-test")
    r = admin_client.post(f"{BASE}/{rid}/runs", json={"provider_id": cloud})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "privacy_ack_required"
    empty = admin_client.post(BASE, json={"title": "Leer"}).json()["id"]
    r = admin_client.post(f"{BASE}/{empty}/runs", json={"provider_id": pid})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "requirement_empty"
    # laeuft schon: zweiter Start, Loeschen von Anforderung und Review gesperrt
    review_run.spawn = lambda fn: None
    assert admin_client.post(f"{BASE}/{rid}/runs", json={"provider_id": pid}).status_code == 202
    assert admin_client.post(f"{BASE}/{rid}/runs", json={"provider_id": pid}).status_code == 409
    assert admin_client.delete(f"{BASE}/{rid}/items/{items[0]}").status_code == 409
    assert admin_client.delete(f"{BASE}/{rid}").status_code == 409
    review_run._active.clear()


def test_review_findings_with_audit(admin_client, editor_client, inline):
    pid = _provider(admin_client)
    ScriptedAi(_replies())
    rid, items = _review(admin_client)
    run_id = admin_client.post(f"{BASE}/{rid}/runs", json={"item_ids": [items[0]], "provider_id": pid}).json()["runs"][0]["id"]
    f = admin_client.get(f"{BASE}/{rid}/runs/{run_id}").json()["findings"]
    out = editor_client.put(f"{BASE}/{rid}/findings/{f[1]['id']}",
                            json={"status": "rejected", "reject_reason": "no_source", "reject_note": " erfunden "}).json()
    x = next(y for y in out["findings"] if y["id"] == f[1]["id"])
    assert x["status"] == "rejected" and x["reject_reason"] == "no_source" and x["reject_note"] == "erfunden"
    assert x["reviewed_by_name"] == "editortest" and x["reviewed_at"]
    # Alle offenen, nur belegte annehmen
    out = editor_client.post(f"{BASE}/{rid}/runs/{run_id}/findings/review",
                             json={"status": "accepted", "only_open": True, "only_quoted": True}).json()
    assert [y["status"] for y in out["findings"]] == ["accepted", "rejected", "open"]
    assert out["accepted_count"] == 1 and out["open_count"] == 1
    # zuruecksetzen loescht Nachweis und Grund
    out = editor_client.put(f"{BASE}/{rid}/findings/{f[1]['id']}", json={"status": "open"}).json()
    x = next(y for y in out["findings"] if y["id"] == f[1]["id"])
    assert x["reviewed_by_name"] is None and x["reject_reason"] is None
    assert editor_client.put(f"{BASE}/{rid}/findings/999999", json={"status": "open"}).status_code == 404


def test_delete_run_item_and_review_remove_findings(admin_client, viewer_client_review, inline):
    pid = _provider(admin_client)
    ScriptedAi(_replies())
    rid, items = _review(admin_client)
    runs = admin_client.post(f"{BASE}/{rid}/runs", json={"provider_id": pid}).json()["runs"]
    assert viewer_client_review.get(f"{BASE}/{rid}/runs/{runs[0]['id']}").status_code == 200
    assert viewer_client_review.post(f"{BASE}/{rid}/runs", json={"provider_id": pid}).status_code == 403
    assert admin_client.delete(f"{BASE}/{rid}/runs/{runs[0]['id']}").status_code == 204
    assert admin_client.get(f"{BASE}/{rid}/runs/{runs[0]['id']}").status_code == 404
    admin_client.delete(f"{BASE}/{rid}/items/{items[1]}")
    assert admin_client.get(f"{BASE}/{rid}/runs").json() == []
    db = SessionLocal()
    try:
        assert db.query(ReviewFinding).count() == 0
    finally:
        db.close()


@pytest.fixture
def viewer_client_review():
    import sys
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client("viewertest", "viewer")


def test_chain_trial_for_review_chain(admin_client):
    pid = _provider(admin_client)
    ai = ScriptedAi(_replies())
    r = admin_client.post("/api/ai/chain/trial", json={"provider_id": pid, "text": REQ, "chain": "review"})
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True and "ISO/IEC/IEEE 29148" in ai.prompts[0] and "INVEST" not in ai.prompts[0]
    assert admin_client.get("/api/ai/chain?chain=review").json()["steps"][0]["role"] == "analyst"
