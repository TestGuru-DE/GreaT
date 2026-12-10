"""Statischer Test (Reviews): Reviews anlegen, Anforderungen importieren, Typ erkennen, Bad-Words je Anforderung."""
import sys

import pytest

from app.database import SessionLocal
from app.models.review import Review, ReviewItem, ReviewListEntry
from app.review import lists as review_lists
from app.review.items import detect_type

from test_ai_analysis import _docx

BASE = "/api/reviews/sessions"
STORY = "Als registrierte Kundin möchte ich einen Rabattcode eingeben, damit ich üblicherweise spare."
REQ = "Das System muss die Suche schnell und benutzerfreundlich anzeigen."


@pytest.fixture(autouse=True)
def _clean():
    def purge():
        db = SessionLocal()
        try:
            db.query(ReviewItem).delete()
            db.query(Review).delete()
            db.query(ReviewListEntry).delete()
            review_lists.seed_review_lists(db, force=True)
            db.commit()
        finally:
            db.close()
    purge()
    yield
    purge()


@pytest.fixture
def viewer_client():
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client("viewertest", "viewer")


def _review(client, **data):
    r = client.post(BASE, json={"title": "Shop-Stories", **data})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.parametrize("text,expected", [
    (STORY, "user_story"),
    ("**User Story SHOP-1**\n\nAls Kunde will ich zahlen.", "user_story"),
    ("As an admin, I want to lock accounts.", "user_story"),
    (REQ, "requirement"),
    ("Also ich will das nicht.", "requirement"),
])
def test_detect_type(text, expected):
    assert detect_type(text) == expected


def test_create_import_text_and_detect_types(editor_client):
    rv = _review(editor_client)
    assert rv["items"] == [] and rv["item_count"] == 0 and rv["language"] == "de"
    r = editor_client.post(f"{BASE}/{rv['id']}/import/text",
                           json={"title": "Stories", "text": f"{STORY}\n\n{REQ}", "mode": "paragraphs"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["added"] == 2
    story, req = out["review"]["items"]
    assert story["item_type"] == "user_story" and story["type_auto"] is True
    assert req["item_type"] == "requirement"
    # Bad-Words je Anforderung (ohne KI)
    assert {h["text"].lower() for h in story["hits"]} == {"üblicherweise"}
    assert {h["text"].lower() for h in req["hits"]} >= {"schnell", "benutzerfreundlich"}
    assert editor_client.get(BASE).json()[0]["item_count"] == 2


def test_import_docx_flattens_headings(editor_client):
    rv = _review(editor_client)
    data, h1, h2 = _docx([("Heading1", "Kapitel"), ("Heading2", "Login"), (None, REQ)])
    r = editor_client.post(f"{BASE}/{rv['id']}/import/file", data={"mode": "auto"},
                           files={"file": ("spec.docx", data, "application/octet-stream")})
    assert r.status_code == 200, r.text
    items = r.json()["review"]["items"]
    assert len(items) == 1 and items[0]["title"] == "Kapitel › Login" and items[0]["source_kind"] == "docx"


def test_import_errors(editor_client):
    rv = _review(editor_client)
    r = editor_client.post(f"{BASE}/{rv['id']}/import/file", data={"mode": "auto"},
                           files={"file": ("x.exe", b"MZ", "application/octet-stream")})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "import_failed"
    assert editor_client.post(f"{BASE}/999999/import/text", json={"text": "x"}).status_code == 404


def test_edit_item_type_manual_and_auto(editor_client):
    rv = _review(editor_client)
    editor_client.post(f"{BASE}/{rv['id']}/import/text", json={"title": "A", "text": REQ})
    item = editor_client.get(f"{BASE}/{rv['id']}").json()["items"][0]
    url = f"{BASE}/{rv['id']}/items/{item['id']}"
    out = editor_client.put(url, json={"title": "Suche", "text": REQ, "key": " REQ-7 ", "item_type": "user_story"}).json()
    x = out["items"][0]
    assert x["item_type"] == "user_story" and x["type_auto"] is False and x["key"] == "REQ-7" and x["title"] == "Suche"
    # ohne Typ: wieder automatisch erkennen
    x = editor_client.put(url, json={"title": "Suche", "text": STORY}).json()["items"][0]
    assert x["item_type"] == "user_story" and x["type_auto"] is True
    assert editor_client.put(url, json={"title": " ", "text": ""}).status_code == 422


def test_language_switch_changes_badword_list(editor_client):
    rv = _review(editor_client, language="en")
    out = editor_client.post(f"{BASE}/{rv['id']}/import/text",
                             json={"text": "The page should load fast and be user-friendly."}).json()
    assert out["review"]["items"][0]["hits"]                              # englische Liste
    out = editor_client.put(f"{BASE}/{rv['id']}", json={"title": "Shop", "language": "de"}).json()
    assert out["language"] == "de" and out["title"] == "Shop"


def test_delete_item_and_review_rights(editor_client, admin_client):
    rv = _review(editor_client)
    editor_client.post(f"{BASE}/{rv['id']}/import/text", json={"text": f"{STORY}\n\n{REQ}", "mode": "paragraphs"})
    items = editor_client.get(f"{BASE}/{rv['id']}").json()["items"]
    out = editor_client.delete(f"{BASE}/{rv['id']}/items/{items[0]['id']}").json()
    assert [x["position"] for x in out["items"]] == [0] and out["item_count"] == 1
    assert editor_client.delete(f"{BASE}/{rv['id']}/items/{items[0]['id']}").status_code == 404
    other = _review(admin_client, title="Fremd")
    r = editor_client.delete(f"{BASE}/{other['id']}")
    assert r.status_code == 403 and r.json()["detail"]["code"] == "review_delete_forbidden"
    assert admin_client.delete(f"{BASE}/{rv['id']}").status_code == 204      # Admin darf alles loeschen
    assert editor_client.get(f"{BASE}/{rv['id']}").status_code == 404


def test_viewer_reads_but_cannot_change(editor_client, viewer_client):
    rv = _review(editor_client)
    assert viewer_client.get(BASE).status_code == 200
    assert viewer_client.get(f"{BASE}/{rv['id']}").status_code == 200
    assert viewer_client.post(BASE, json={"title": "X"}).status_code == 403
    assert viewer_client.post(f"{BASE}/{rv['id']}/import/text", json={"text": REQ}).status_code == 403
    assert viewer_client.delete(f"{BASE}/{rv['id']}").status_code == 403


def test_v1_alias(editor_client):
    rv = _review(editor_client)
    assert editor_client.get(f"/api/v1/reviews/sessions/{rv['id']}").status_code == 200
