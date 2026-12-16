"""Kategorie umbenennen mit Konflikterkennung ueber das Versionsfeld."""
import itertools

_counter = itertools.count()


def _category(client):
    pid = client.post("/api/projects", json={"name": f"Ren-{next(_counter)}"}).json()["id"]
    return client.post(f"/api/projects/{pid}/categories", json={"name": "Alt", "order_index": 0}).json()


def test_category_read_has_version(auth_client):
    cat = _category(auth_client)
    assert cat["version"] == 0


def test_second_rename_with_stale_version_conflicts(auth_client):
    cat = _category(auth_client)
    r1 = auth_client.patch(f"/api/categories/{cat['id']}/rename", json={"name": "Alter-A", "version": cat["version"]})
    assert r1.status_code == 200
    assert r1.json()["version"] == cat["version"] + 1
    r2 = auth_client.patch(f"/api/categories/{cat['id']}/rename", json={"name": "Alter-B", "version": cat["version"]})
    assert r2.status_code == 409
    assert r2.json()["detail"]["type"] == "version_conflict"


def test_rename_without_version_still_works(auth_client):
    cat = _category(auth_client)
    assert auth_client.patch(f"/api/categories/{cat['id']}/rename", json={"name": "Neu"}).status_code == 200
