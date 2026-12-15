"""Einsteiger-Tour: Fortschritt je Benutzer, Zuruecksetzen ueber die Einstellungen und nach "Datenbank zuruecksetzen"."""
from tests.conftest import _make_token_client


def test_new_user_has_empty_tour_state():
    c = _make_token_client("tour_neu", "editor")
    c.post("/auth/me/tour/reset")
    assert c.get("/auth/me/tour").json() == {"seen": False, "dismissed": False, "completed": []}


def test_complete_lessons_once_and_per_user():
    a = _make_token_client("tour_a", "editor")
    b = _make_token_client("tour_b", "viewer")
    a.post("/auth/me/tour/reset")
    b.post("/auth/me/tour/reset")
    assert a.post("/auth/me/tour/complete", json={"lesson": "create_project"}).json()["completed"] == ["create_project"]
    a.post("/auth/me/tour/complete", json={"lesson": "create_project"})
    assert a.post("/auth/me/tour/complete", json={"lesson": "generate"}).json()["completed"] == ["create_project", "generate"]
    assert b.get("/auth/me/tour").json()["completed"] == []


def test_invalid_lesson_ids_are_rejected():
    c = _make_token_client("tour_c", "editor")
    for bad in ("", "Grossbuchstaben", "mit leerzeichen", "x" * 41, "<script>"):
        assert c.post("/auth/me/tour/complete", json={"lesson": bad}).status_code == 422


def test_seen_dismissed_and_reset():
    c = _make_token_client("tour_d", "viewer")
    c.post("/auth/me/tour/reset")
    c.post("/auth/me/tour/complete", json={"lesson": "open_project"})
    assert c.put("/auth/me/tour", json={"seen": True, "dismissed": True}).json() == {
        "seen": True, "dismissed": True, "completed": ["open_project"]}
    assert c.post("/auth/me/tour/reset").json() == {"seen": False, "dismissed": False, "completed": []}


def test_tour_needs_login(client):
    assert client.get("/auth/me/tour").status_code == 401


def test_database_reset_offers_tour_again(admin_client):
    c = _make_token_client("tour_e", "editor")
    c.put("/auth/me/tour", json={"seen": True, "dismissed": True})
    assert admin_client.post("/api/backup/reset", json={"current_password": "testpass123"}).status_code == 200
    assert c.get("/auth/me/tour").json() == {"seen": False, "dismissed": False, "completed": []}
