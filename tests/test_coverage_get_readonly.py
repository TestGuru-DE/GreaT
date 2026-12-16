"""GET /generations/{gid}/coverage schreibt nicht in die Datenbank.

Die Abdeckung wird beim Erzeugen gespeichert. Fehlt sie (Altbestand), rechnet GET und haelt
das Ergebnis im Prozess; die Generierungsliste zeigt den Wert trotzdem.
Gilt auch für Leser und archivierte Projekte.
"""
from app import models


def _project(client, name):
    pid = client.post("/api/projects", json={"name": name}).json()["id"]
    for cat, vals in (("A", ("a1", "a2")), ("B", ("b1", "b2"))):
        cid = client.post(f"/api/projects/{pid}/categories", json={"name": cat}).json()["id"]
        for v in vals:
            client.post(f"/api/categories/{cid}/values", json={"value": v})
    gid = client.post(f"/api/projects/{pid}/generate", json={"strategy": "pairwise"}).json()["generation_id"]
    return pid, gid


def _meta(db, gid):
    db.expire_all()
    return db.get(models.Generation, gid).coverage_meta


def _as_legacy(db, gid):
    """Altbestand: Generierung ohne gespeicherte Abdeckung."""
    from app.routers import api_coverage
    db.get(models.Generation, gid).coverage_meta = None
    db.commit()
    with api_coverage._memory_lock:
        api_coverage._memory_cache.clear()


def test_get_coverage_does_not_write(auth_client, db_session):
    pid, gid = _project(auth_client, "CoverageNurLesen")
    stored = _meta(db_session, gid)
    assert stored is not None  # beim Erzeugen gespeichert
    assert auth_client.get(f"/api/generations/{gid}/coverage").json()["cached"] is True
    assert _meta(db_session, gid) == stored

    _as_legacy(db_session, gid)
    first = auth_client.get(f"/api/generations/{gid}/coverage")
    assert first.status_code == 200
    assert first.json()["cached"] is False
    assert _meta(db_session, gid) is None
    second = auth_client.get(f"/api/generations/{gid}/coverage")
    assert second.json()["cached"] is True
    assert second.json()["coverage_2wise"] == first.json()["coverage_2wise"]
    gens = auth_client.get(f"/api/projects/{pid}/generations").json()
    assert gens[0]["coverage_2wise_pct"] == first.json()["coverage_2wise"]["percentage"]


def test_get_coverage_archived_project_does_not_write(auth_client, db_session):
    pid, gid = _project(auth_client, "CoverageArchiviert")
    _as_legacy(db_session, gid)
    assert auth_client.post(f"/api/projects/{pid}/archive").status_code == 200
    r = auth_client.get(f"/api/generations/{gid}/coverage")
    assert r.status_code == 200
    assert _meta(db_session, gid) is None


def test_model_change_invalidates_cached_coverage(auth_client, db_session):
    pid, gid = _project(auth_client, "CoverageModellAenderung")
    auth_client.get(f"/api/generations/{gid}/coverage")
    cid = auth_client.post(f"/api/projects/{pid}/categories", json={"name": "C"}).json()["id"]
    auth_client.post(f"/api/categories/{cid}/values", json={"value": "c1"})
    assert auth_client.get(f"/api/generations/{gid}/coverage").json()["cached"] is False
