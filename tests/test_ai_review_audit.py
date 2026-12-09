"""Pruefung der KI-Vorschlaege absichern: Pruefnachweis, Ablehnungsgrund, "Nur belegte annehmen".

Es wird keine echte KI angesprochen (siehe test_ai_rules).
"""
import sys

import pytest

from test_ai_rules import _by_name, _clean, _set, _values_run  # noqa: F401


@pytest.fixture
def viewer_client():
    conftest = next(m for name, m in list(sys.modules.items())
                    if name.split(".")[-1] == "conftest" and hasattr(m, "_make_token_client"))
    return conftest._make_token_client("viewertest", "viewer")


def _review(client, aid, run, **data):
    r = client.post(f"/api/ai/analyses/{aid}/runs/{run['id']}/suggestions/review", json=data)
    assert r.status_code == 200, r.text
    return r.json()


def test_review_records_who_and_when_and_reopen_clears_it(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client)
    s = _by_name(run)
    assert all(x["reviewed_by_name"] is None and x["reviewed_at"] is None for x in run["suggestions"])
    out = _by_name(_set(editor_client, aid, s[("value", "Inland")]["id"], status="accepted"))
    inland, ziel = out[("value", "Inland")], out[("category", "Ziel")]
    assert inland["reviewed_by_name"] == "editortest" and inland["reviewed_at"]
    assert ziel["status"] == "accepted" and ziel["reviewed_by_name"] == "editortest"    # mitgezogen
    out = _by_name(_set(editor_client, aid, inland["id"], status="open"))
    assert out[("value", "Inland")]["reviewed_by_name"] is None and out[("value", "Inland")]["reviewed_at"] is None


def test_reject_reason_is_optional_and_only_for_rejected(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client)
    sid = _by_name(run)[("value", "Welt")]["id"]
    # Grund nur bei abgelehnten Vorschlaegen
    r = editor_client.put(f"/api/ai/analyses/{aid}/suggestions/{sid}", json={"reject_reason": "wrong"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "reason_requires_rejected"
    out = _by_name(_set(editor_client, aid, sid, status="rejected"))
    assert out[("value", "Welt")]["reject_reason"] is None                           # ohne Grund erlaubt
    out = _by_name(_set(editor_client, aid, sid, status="rejected", reject_reason="duplicate",
                        reject_note="  steht schon unter EU  "))
    welt = out[("value", "Welt")]
    assert welt["reject_reason"] == "duplicate" and welt["reject_note"] == "steht schon unter EU"
    out = _by_name(_set(editor_client, aid, sid, reject_reason=""))                 # Grund entfernen
    assert out[("value", "Welt")]["reject_reason"] is None and out[("value", "Welt")]["reject_note"]
    r = editor_client.put(f"/api/ai/analyses/{aid}/suggestions/{sid}", json={"reject_reason": "egal"})
    assert r.status_code == 422
    # Annehmen loescht Grund und Notiz
    out = _by_name(_set(editor_client, aid, sid, status="accepted"))
    assert out[("value", "Welt")]["reject_reason"] is None and out[("value", "Welt")]["reject_note"] is None


def test_accept_only_quoted_suggestions(admin_client, editor_client):
    _, aid, run = _values_run(admin_client, editor_client)
    unquoted = {x["id"] for x in run["suggestions"] if x["quote_start"] is None}
    assert unquoted, "Testdaten brauchen Vorschlaege ohne Beleg"
    out = _review(editor_client, aid, run, status="accepted", only_quoted=True)
    for x in out["suggestions"]:
        if x["id"] in unquoted and x["kind"] == "value":
            assert x["status"] == "open", x["name"]                 # ohne Beleg bleibt offen
        elif x["quote_start"] is not None:
            assert x["status"] == "accepted" and x["reviewed_by_name"] == "editortest", x["name"]
    # Ohne Einschraenkung werden auch die unbelegten angenommen
    out = _review(editor_client, aid, run, status="accepted")
    assert {x["status"] for x in out["suggestions"]} == {"accepted"}


def test_viewer_cannot_review(admin_client, editor_client, viewer_client):
    _, aid, run = _values_run(admin_client, editor_client)
    sid = run["suggestions"][0]["id"]
    r = viewer_client.put(f"/api/ai/analyses/{aid}/suggestions/{sid}", json={"status": "rejected"})
    assert r.status_code == 403
