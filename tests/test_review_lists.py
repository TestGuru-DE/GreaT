"""Statischer Test (Reviews): Bad-Word-Liste, Checkliste und Schnellpruefung ohne KI."""
import sys

import pytest

from app.database import SessionLocal
from app.models.review import ReviewListEntry
from app.review import lists as review_lists

BASE = "/api/reviews"


@pytest.fixture(autouse=True)
def fresh_lists():
    """Jeder Test beginnt mit den mitgelieferten Listen."""
    db = SessionLocal()
    try:
        db.query(ReviewListEntry).delete()
        review_lists.seed_review_lists(db, force=True)
    finally:
        db.close()
    yield


@pytest.fixture
def viewer_client():
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client("viewertest", "viewer")


def _entries(client, kind, language="de"):
    r = client.get(f"{BASE}/lists", params={"kind": kind, "language": language})
    assert r.status_code == 200, r.text
    return r.json()


def test_default_lists_are_seeded_in_both_languages(auth_client):
    for kind in ("badword", "check"):
        for lang in ("de", "en"):
            rows = _entries(auth_client, kind, lang)
            assert len(rows) >= 15
            assert all(r["origin"] == "default" and r["active"] for r in rows)
    terms = {r["term"] for r in _entries(auth_client, "badword")}
    assert {"üblich*", "ähnlich*", "so wie", "vergleichsweise", "mach es gut", "modern*"} <= terms


def test_scan_marks_badwords_with_endings_and_boundaries(auth_client):
    text = "Die Seite soll übliche Standards erfüllen, ggf. schnell laden und so wie bisher modern aussehen. Gutschein."
    r = auth_client.post(f"{BASE}/scan", json={"text": text, "language": "de"})
    assert r.status_code == 200, r.text
    hits = r.json()["hits"]
    found = [h["text"] for h in hits]
    assert found == ["übliche", "ggf.", "schnell", "so wie", "modern"]
    first = hits[0]
    assert text[first["start"]:first["end"]] == "übliche"
    assert first["term"] == "üblich*" and first["hint"]
    assert "Gutschein" not in found


def test_scan_respects_language_and_inactive_entries(auth_client):
    [modern] = [e for e in _entries(auth_client, "badword") if e["term"] == "modern*"]
    r = auth_client.put(f"{BASE}/lists/{modern['id']}", json={"term": "modern*", "hint": "", "active": False})
    assert r.status_code == 200, r.text
    hits = auth_client.post(f"{BASE}/scan", json={"text": "modern and fast", "language": "de"}).json()["hits"]
    assert hits == []
    hits = auth_client.post(f"{BASE}/scan", json={"text": "modern and fast", "language": "en"}).json()["hits"]
    assert [h["text"] for h in hits] == ["modern", "fast"]


def test_writer_maintains_lists_and_duplicates_are_rejected(auth_client):
    r = auth_client.post(f"{BASE}/lists", json={"kind": "badword", "language": "de", "term": "zügig*",
                                                "hint": "Frist angeben."})
    assert r.status_code == 201, r.text
    entry = r.json()
    assert entry["origin"] == "user" and entry["updated_by_name"] == "testuser"
    assert entry["position"] == max(e["position"] for e in _entries(auth_client, "badword"))
    assert auth_client.post(f"{BASE}/lists", json={"kind": "badword", "term": "ZÜGIG*"}).status_code == 409
    assert auth_client.post(f"{BASE}/lists", json={"kind": "badword", "term": " * "}).status_code == 422
    assert auth_client.post(f"{BASE}/lists", json={"kind": "check", "term": "a\nb"}).status_code == 422

    hits = auth_client.post(f"{BASE}/scan", json={"text": "Bitte zügige Bearbeitung."}).json()["hits"]
    assert [h["text"] for h in hits] == ["zügige"]

    assert auth_client.delete(f"{BASE}/lists/{entry['id']}").status_code == 204
    assert auth_client.delete(f"{BASE}/lists/{entry['id']}").status_code == 404


def test_missing_defaults_can_be_restored(auth_client):
    [usual] = [e for e in _entries(auth_client, "badword") if e["term"] == "üblich*"]
    auth_client.delete(f"{BASE}/lists/{usual['id']}")
    r = auth_client.post(f"{BASE}/lists/defaults", json={"kind": "badword", "language": "de"})
    assert r.json() == {"added": 1}
    assert auth_client.post(f"{BASE}/lists/defaults", json={"kind": "badword", "language": "de"}).json() == {"added": 0}


def test_seeding_runs_once_so_deleted_defaults_stay_deleted(auth_client):
    [usual] = [e for e in _entries(auth_client, "badword") if e["term"] == "üblich*"]
    auth_client.delete(f"{BASE}/lists/{usual['id']}")
    db = SessionLocal()
    try:
        review_lists.seed_review_lists(db)
    finally:
        db.close()
    assert "üblich*" not in {e["term"] for e in _entries(auth_client, "badword")}


def test_viewer_reads_and_scans_but_cannot_change(viewer_client):
    assert _entries(viewer_client, "check")
    assert viewer_client.post(f"{BASE}/scan", json={"text": "usw."}).status_code == 200
    assert viewer_client.post(f"{BASE}/lists", json={"kind": "check", "term": "x"}).status_code == 403
    assert viewer_client.post(f"{BASE}/lists/defaults", json={"kind": "check"}).status_code == 403


def test_v1_alias_and_login_required(client, auth_client):
    assert auth_client.get("/api/v1/reviews/lists", params={"kind": "check"}).status_code == 200
    assert client.get(f"{BASE}/lists", params={"kind": "check"}).status_code == 401
