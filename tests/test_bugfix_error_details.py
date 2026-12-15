"""Fehlermeldungen der API geben keine internen Ausnahmetexte (Pfade, SQL) preis; Details nur im Log."""
import io
import itertools
import json
import zipfile

import httpx

from app import model_io

_counter = itertools.count()
SECRET = "geheim C:/intern/great.db SELECT * FROM users"


def _boom(*_a, **_k):
    raise RuntimeError(SECRET)


def _model(client) -> tuple[int, dict]:
    pid = client.post("/api/projects", json={"name": f"Err-{next(_counter)}"}).json()["id"]
    cid = client.post(f"/api/projects/{pid}/categories", json={"name": "A", "order_index": 0}).json()["id"]
    client.post(f"/api/categories/{cid}/values", json={"value": "x"})
    return pid, client.get(f"/api/v1/projects/{pid}/model?format=json").json()


def test_import_model_hides_exception_text(auth_client, monkeypatch):
    _, data = _model(auth_client)
    monkeypatch.setattr(model_io, "apply_model", _boom)
    data["project_name"] = f"Neu-{next(_counter)}"
    r = auth_client.post("/api/v1/projects/import-model", content=json.dumps(data),
                         headers={"Content-Type": "application/json"})
    assert r.status_code == 400
    assert "geheim" not in r.text and "SELECT" not in r.text


def test_model_preview_and_update_hide_exception_text(auth_client, monkeypatch):
    pid, data = _model(auth_client)
    monkeypatch.setattr(model_io, "diff_model", _boom)
    monkeypatch.setattr(model_io, "apply_model", _boom)
    r = auth_client.post(f"/api/v1/projects/{pid}/model/preview", json=data)
    assert r.status_code == 500 and "geheim" not in r.text
    r = auth_client.put(f"/api/v1/projects/{pid}/model", json=data)
    assert r.status_code == 500 and "geheim" not in r.text


def test_backup_with_invalid_format_hides_validation_text(admin_client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("backup.json", json.dumps({"version": "2.0", "projects": [{"name": SECRET, "categories": 7}]}))
    r = admin_client.post("/api/backup/restore", files={"file": ("b.zip", buf.getvalue(), "application/zip")},
                          data={"current_password": "testpass123"})
    assert r.status_code == 400
    assert "geheim" not in r.text and "categories" not in r.text
    assert r.json()["code"] == "backup_invalid_format"


def test_bugmagnet_download_error_hides_exception_text(admin_client, monkeypatch):
    async def fail(*_a, **_k):
        raise httpx.ConnectError(SECRET)

    monkeypatch.setattr(httpx.AsyncClient, "get", fail)
    for path in ("/api/datanodes/bugmagnet-import", "/api/dataclasses/bugmagnet-import"):
        r = admin_client.post(path)
        assert r.status_code == 502, path
        assert "geheim" not in r.text
