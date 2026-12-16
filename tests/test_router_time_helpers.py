"""Zeitstempel: einheitlich UTC, Ausgabe immer mit Zeitzone.

- Router-Helfer _iso: naive Werte aus der Datenbank gelten als UTC
- Prüfnachweis (reviewed_at) wird als UTC gesetzt, ohne die Zeitzone zu entfernen
- Projektinformationen: Änderungszeitpunkt in UTC (nicht lokale Zeit)
"""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.routers import api_ai_analysis, api_reviews, api_story_splits

ROUTERS = [api_ai_analysis, api_reviews, api_story_splits]


@pytest.mark.parametrize("mod", ROUTERS, ids=lambda m: m.__name__.rsplit(".", 1)[-1])
def test_iso_marks_naive_values_as_utc(mod):
    assert mod._iso(datetime(2026, 1, 2, 10, 0)) == "2026-01-02T10:00:00+00:00"
    assert mod._iso(datetime(2026, 1, 2, 10, 0, tzinfo=timezone.utc)) == "2026-01-02T10:00:00+00:00"
    assert mod._iso(None) is None


@pytest.mark.parametrize("mod", ROUTERS, ids=lambda m: m.__name__.rsplit(".", 1)[-1])
def test_set_status_keeps_utc_timezone(mod):
    obj = SimpleNamespace(status="open", reviewed_by_name=None, reviewed_at=None,
                          reject_reason="x", reject_note="y")
    mod._set_status(obj, "accepted", "prüfer")
    assert obj.reviewed_by_name == "prüfer"
    assert obj.reviewed_at.utcoffset() is not None
    assert obj.reviewed_at.utcoffset().total_seconds() == 0
    assert obj.reject_reason is None and obj.reject_note is None
    mod._set_status(obj, "open", "prüfer")
    assert obj.reviewed_at is None and obj.reviewed_by_name is None


def test_project_info_last_modified_is_utc(auth_client, db_session, monkeypatch):
    from app import models
    from app.routers import api_project_info

    class _FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return datetime(2026, 6, 1, 14, 0)  # lokale Zeit (UTC+2)
            return datetime(2026, 6, 1, 12, 0, tzinfo=tz)

    monkeypatch.setattr(api_project_info, "datetime", _FakeDatetime)
    pid = auth_client.post("/api/projects", json={"name": "InfoZeitzone"}).json()["id"]
    r = auth_client.put(f"/api/projects/{pid}/info", json={})
    assert r.status_code == 200, r.text
    db_session.expire_all()
    stamp = db_session.get(models.Project, pid).last_modified_at
    assert stamp.replace(tzinfo=None) == datetime(2026, 6, 1, 12, 0)
