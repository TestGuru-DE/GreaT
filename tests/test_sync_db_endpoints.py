"""Endpunkte mit synchronem Datenbankzugriff laufen als def im Threadpool, nicht als async def.

Sonst blockiert die Datenbankarbeit die Event-Loop des Servers.
"""
import inspect

import pytest

from app.routers import api_backup, api_dataclasses, api_datanodes, api_projects

ENDPOINTS = [
    api_backup.restore_backup,
    api_projects.import_project_archive,
    api_datanodes.import_bugmagnet,
    api_datanodes.import_user_datanodes,
    api_dataclasses.import_user_dataclasses,
    api_dataclasses.import_bugmagnet,
]


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=lambda f: f"{f.__module__.rsplit('.', 1)[-1]}.{f.__name__}")
def test_db_endpoint_is_sync(endpoint):
    assert not inspect.iscoroutinefunction(endpoint)


def test_uploads_still_read(auth_client):
    r = auth_client.post("/api/dataclasses/import-user",
                         files={"file": ("d.json", b'{"dataclasses": []}', "application/json")})
    assert r.status_code == 200, r.text
    r = auth_client.post("/api/datanodes/import-user",
                         files={"file": ("n.json", b'{"nodes": []}', "application/json")})
    assert r.status_code in (200, 400), r.text
