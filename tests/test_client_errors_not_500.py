"""Fehlerhafte Eingaben führen zu 4xx statt 500.

- CSV-Export in cp1252/ISO-8859-1 mit Zeichen außerhalb des Zeichensatzes
- Zerlegen einer Anforderung mit Steuerzeichen im Titel
- Listen-Vorschlag der KI ohne gültige Liste (beschädigtes KI-JSON)
"""
import json

from app.database import SessionLocal
from app.models.review import ReviewRun

from test_ai_analysis import _analysis, _reqs, _upload
from test_review_report import BASE, _done_run, inline  # noqa: F401


def _generation_with(client, value):
    pid = client.post("/api/projects", json={"name": "ExportZeichensatz"}).json()["id"]
    cid = client.post(f"/api/projects/{pid}/categories", json={"name": "Zeichen"}).json()["id"]
    client.post(f"/api/categories/{cid}/values", json={"value": value})
    return client.post(f"/api/projects/{pid}/generate", json={"strategy": "all"}).json()["generation_id"]


def test_csv_export_unencodable_characters_returns_422(auth_client):
    gid = _generation_with(auth_client, "Haken ✓ 中")
    for enc in ("cp1252", "iso-8859-1"):
        r = auth_client.get(f"/api/generations/{gid}/export/csv?encoding={enc}")
        assert r.status_code == 422, r.text
        assert r.json()["detail"]["code"] == "export_encoding_unsupported"
    assert auth_client.get(f"/api/generations/{gid}/export/csv?encoding=utf-8").status_code == 200


def test_split_with_control_chars_in_title_returns_422(editor_client):
    aid = _analysis(editor_client)
    _upload(editor_client, aid, "story.txt", "Teil eins.\n\nTeil zwei.".encode())
    rid = _reqs(editor_client, aid)[0]["id"]
    r = editor_client.post(f"/api/ai/analyses/{aid}/requirements/{rid}/split",
                           json={"parts": [{"title": "A\tB", "text": "Teil eins."}, {"text": "Teil zwei."}]})
    assert r.status_code == 422, r.text


def test_list_suggestion_without_list_returns_422(admin_client, inline):  # noqa: F811
    rid, _items, run = _done_run(admin_client)
    db = SessionLocal()
    try:
        db.get(ReviewRun, run["id"]).list_suggestions_json = json.dumps([{"term": "ohne Liste"}])
        db.commit()
    finally:
        db.close()
    r = admin_client.post(f"{BASE}/{rid}/runs/{run['id']}/list-suggestions/0", json={"action": "adopt"})
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["code"] == "list_suggestion_invalid"
