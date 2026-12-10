"""KI-Review: Bericht (Markdown/CSV) und Uebernahme der Listen-Vorschlaege der KI."""
import csv
import io
import json

from app.models.review import ReviewListEntry
from app.database import SessionLocal

from test_ai_runs import ScriptedAi, _provider
from test_review_ai import BASE, FINAL, REQ, STORY, _clean, _review, inline, viewer_client_review  # noqa: F401


def _done_run(client, item_index=0, final=FINAL):
    pid = _provider(client)
    ScriptedAi(["Befunde …", "1. Ok", json.dumps(final, ensure_ascii=False)])
    rid, items = _review(client)
    run = client.post(f"{BASE}/{rid}/runs", json={"item_ids": [items[item_index]], "provider_id": pid}).json()["runs"][0]
    return rid, items, client.get(f"{BASE}/{rid}/runs/{run['id']}").json()


def test_report_contains_only_accepted_findings(admin_client, inline):
    rid, items, run = _done_run(admin_client)
    f = run["findings"]
    admin_client.put(f"{BASE}/{rid}/findings/{f[0]['id']}", json={"status": "accepted"})
    admin_client.put(f"{BASE}/{rid}/findings/{f[1]['id']}", json={"status": "rejected"})
    r = admin_client.get(f"{BASE}/{rid}/report")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/markdown")
    assert 'filename="review-Shop.md"' in r.headers["content-disposition"]
    md = r.text
    assert md.startswith("# Review-Bericht: Shop")
    assert "Anforderungen: 2 · Mit KI-Review: 1 · Angenommene Befunde: 1" in md
    assert "**[hoch] Eindeutig:** „schnell“ ist nicht messbar." in md
    assert "Zitat: „schnell bezahlen“" in md and "Vorschlag: Zeit mit Einheit angeben" in md
    assert "Fehlerfall fehlt" not in md                             # abgelehnt
    assert "Noch nicht geprüfte Befunde: 1" in md and "Noch offene Befunde: 1." in md   # offener Befund
    assert "| Eindeutig | 2 |" in md and "| Testbar | 5 |" in md
    assert "Noch kein abgeschlossenes KI-Review." in md             # zweite Anforderung
    assert "Gefundene Bad-Words: „schnell“" in md
    assert "| 1 | Als Kundin" in md and "| 3,3 | 1 | 1 |" in md


def test_report_csv(admin_client, viewer_client_review, inline):
    rid, items, run = _done_run(admin_client)
    admin_client.post(f"{BASE}/{rid}/runs/{run['id']}/findings/review", json={"status": "accepted"})
    r = viewer_client_review.get(f"{BASE}/{rid}/report?format=csv")      # Lesen duerfen alle
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert r.content.startswith(b"\xef\xbb\xbf")
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig")), delimiter=";"))
    assert rows[0][:3] == ["Kennung", "Anforderung", "Typ"] and len(rows) == 4
    assert rows[1][2] == "User Story" and rows[1][4] == "Eindeutig" and rows[1][5] == "hoch"
    assert rows[1][9] == "testadmin"


def test_report_csv_escapes_formulas(admin_client, inline):
    final = dict(FINAL, findings=[{"criterion": "correct", "severity": "low", "issue": "=HYPERLINK(\"x\")"}])
    rid, items, run = _done_run(admin_client, final=final)
    admin_client.post(f"{BASE}/{rid}/runs/{run['id']}/findings/review", json={"status": "accepted"})
    rows = list(csv.reader(io.StringIO(admin_client.get(f"{BASE}/{rid}/report?format=csv").content.decode("utf-8-sig")),
                           delimiter=";"))
    assert rows[1][6].startswith("'=")


def test_report_english(admin_client, inline):
    rid = admin_client.post(BASE, json={"title": "Login", "language": "en"}).json()["id"]
    admin_client.post(f"{BASE}/{rid}/import/text", json={"text": "As a user I want to log in fast."})
    md = admin_client.get(f"{BASE}/{rid}/report").text
    assert md.startswith("# Review report: Login") and "No completed AI review yet." in md
    assert admin_client.get(f"{BASE}/999999/report").status_code == 404


def test_adopt_and_dismiss_list_suggestions(admin_client, editor_client, inline):
    rid, items, run = _done_run(admin_client)
    sugg = run["list_suggestions"]
    assert sugg == [{"index": 0, "list": "badword", "term": "ehestmöglich", "hint": "Frist nennen", "status": "open",
                     "in_list": False, "decided_by_name": None}]
    url = f"{BASE}/{rid}/runs/{run['id']}/list-suggestions/0"
    out = editor_client.post(url, json={"action": "adopt", "term": "ehestmöglich*", "hint": " Frist mit Datum nennen "}).json()
    x = out["list_suggestions"][0]
    assert x["status"] == "adopted" and x["in_list"] is True and x["decided_by_name"] == "editortest"
    db = SessionLocal()
    try:
        e = db.query(ReviewListEntry).filter(ReviewListEntry.term == "ehestmöglich*").one()
        assert (e.kind, e.language, e.origin, e.hint, e.active) == ("badword", "de", "ai", "Frist mit Datum nennen", True)
    finally:
        db.close()
    # Bad-Word wirkt sofort in der Markierung
    assert editor_client.post("/api/reviews/scan", json={"text": "Bitte ehestmögliche Antwort"}).json()["hits"]
    r = editor_client.post(url, json={"action": "reopen"})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "list_suggestion_adopted"
    assert editor_client.post(f"{BASE}/{rid}/runs/{run['id']}/list-suggestions/5", json={"action": "dismiss"}).status_code == 404


def test_dismiss_reopen_and_duplicate(admin_client, inline):
    final = dict(FINAL, list_suggestions=[{"list": "badword", "term": "schnell*", "hint": "x"},
                                          {"list": "check", "term": "Datenschutz", "hint": "y"}])
    rid, items, run = _done_run(admin_client, final=final)
    assert run["list_suggestions"][0]["in_list"] is True                 # steht schon in der Liste
    url = f"{BASE}/{rid}/runs/{run['id']}/list-suggestions"
    r = admin_client.post(f"{url}/0", json={"action": "adopt"})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "review_entry_exists"
    out = admin_client.post(f"{url}/1", json={"action": "dismiss"}).json()
    assert out["list_suggestions"][1]["status"] == "dismissed"
    out = admin_client.post(f"{url}/1", json={"action": "reopen"}).json()
    assert out["list_suggestions"][1]["status"] == "open" and out["list_suggestions"][1]["decided_by_name"] is None


def test_viewer_cannot_adopt(admin_client, viewer_client_review, inline):
    rid, items, run = _done_run(admin_client)
    r = viewer_client_review.post(f"{BASE}/{rid}/runs/{run['id']}/list-suggestions/0", json={"action": "adopt"})
    assert r.status_code == 403
