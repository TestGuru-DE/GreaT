"""Datenknoten: System-Katalog nur durch Admins aenderbar; Export/Import eigener Knoten."""
import io
import json

import pytest

from app.database import SessionLocal
from app import models


@pytest.fixture
def system_node():
    db = SessionLocal()
    try:
        node = models.DataNode(name="SysKnoten", parent_id=None, is_system=True, source="bugmagnet")
        db.add(node)
        db.flush()
        val = models.DataNodeValue(node_id=node.id, value="sys-wert", sort_order=0)
        db.add(val)
        db.commit()
        return node.id, val.id
    finally:
        db.close()


def _code(resp):
    return resp.json().get("code")


def test_editor_cannot_rename_system_node(auth_client, system_node):
    nid, _ = system_node
    r = auth_client.put(f"/api/datanodes/{nid}", json={"name": "von-Editor"})
    assert r.status_code == 403
    assert _code(r) == "system_datanode_admin_only"
    db = SessionLocal()
    try:
        assert db.get(models.DataNode, nid).name == "SysKnoten"
    finally:
        db.close()


def test_editor_cannot_delete_system_node_or_values(auth_client, system_node):
    nid, vid = system_node
    assert auth_client.delete(f"/api/datanodes/{nid}").status_code == 403
    assert auth_client.delete(f"/api/datanodes/{nid}/values/{vid}").status_code == 403
    assert auth_client.post(f"/api/datanodes/{nid}/values", json={"value": "neu"}).status_code == 403
    assert auth_client.post("/api/datanodes", json={"name": "Kind", "parent_id": nid}).status_code == 403
    db = SessionLocal()
    try:
        assert db.get(models.DataNode, nid) is not None
        assert db.get(models.DataNodeValue, vid) is not None
    finally:
        db.close()


def test_editor_cannot_move_own_node_into_system_catalog(auth_client, system_node):
    nid, _ = system_node
    own = auth_client.post("/api/datanodes", json={"name": "Eigen"}).json()["id"]
    assert auth_client.put(f"/api/datanodes/{own}", json={"parent_id": nid}).status_code == 403


def test_admin_can_change_system_node(admin_client, system_node):
    nid, vid = system_node
    assert admin_client.put(f"/api/datanodes/{nid}", json={"name": "Admin-Name"}).status_code == 200
    assert admin_client.delete(f"/api/datanodes/{nid}/values/{vid}").status_code == 200
    assert admin_client.delete(f"/api/datanodes/{nid}").status_code == 200


def test_editor_still_changes_own_nodes(auth_client):
    nid = auth_client.post("/api/datanodes", json={"name": "Meins"}).json()["id"]
    assert auth_client.put(f"/api/datanodes/{nid}", json={"name": "Meins2"}).status_code == 200
    assert auth_client.post(f"/api/datanodes/{nid}/values", json={"value": "x"}).status_code == 200
    assert auth_client.delete(f"/api/datanodes/{nid}").status_code == 200


# ---------------------------------------------------------------------------
# Export/Import eigener Datenknoten
# ---------------------------------------------------------------------------

def test_export_user_datanodes(auth_client, system_node):
    nid = auth_client.post("/api/datanodes", json={"name": "Export-Wurzel"}).json()["id"]
    auth_client.post(f"/api/datanodes/{nid}/values", json={"value": "a"})
    auth_client.post("/api/datanodes", json={"name": "Kind", "parent_id": nid})
    r = auth_client.get("/api/datanodes/export-user")
    assert r.status_code == 200
    body = r.json()
    names = [n["name"] for n in body["datanodes"]]
    assert "Export-Wurzel" in names and "SysKnoten" not in names
    root = next(n for n in body["datanodes"] if n["name"] == "Export-Wurzel")
    assert root["values"] == ["a"] and root["children"][0]["name"] == "Kind"


def _upload(client, payload, raw: bytes | None = None):
    data = raw if raw is not None else json.dumps(payload).encode("utf-8")
    return client.post("/api/datanodes/import-user",
                       files={"file": ("nodes.json", io.BytesIO(data), "application/json")})


def test_import_user_datanodes_v2_and_legacy(auth_client):
    r = _upload(auth_client, {"version": "2.0", "datanodes": [
        {"name": "Import-A", "values": ["1", "2"], "children": [{"name": "Import-A1", "values": ["x"]}]}]})
    assert r.status_code == 200, r.text
    assert r.json()["imported"] == 1
    r = _upload(auth_client, {"dataclasses": [{"name": "Alt", "values": ["v"]}]})
    assert r.status_code == 200 and r.json()["imported"] == 1
    r = _upload(auth_client, {"Legacy": ["l1"]})
    assert r.status_code == 200 and r.json()["imported"] == 1
    tree = auth_client.get("/api/datanodes/tree").json()
    names = {n["name"] for n in tree}
    assert {"Import-A", "Alt", "Legacy"} <= names


def test_import_user_rejects_invalid_structure(auth_client):
    assert _upload(auth_client, None, raw=b"[1, 2]").status_code == 400
    assert _upload(auth_client, None, raw=b"kein json").status_code == 400
    r = _upload(auth_client, {"datanodes": [{"name": 5, "values": "x"}]})
    assert r.status_code == 400


def test_import_user_limits_depth(auth_client):
    node = {"name": "tief", "values": []}
    for _ in range(60):
        node = {"name": "tief", "values": [], "children": [node]}
    r = _upload(auth_client, {"datanodes": [node]})
    assert r.status_code == 400


def test_import_user_limits_file_size(auth_client):
    big = b'{"datanodes": [], "pad": "' + b"x" * (6 * 1024 * 1024) + b'"}'
    r = _upload(auth_client, None, raw=big)
    assert r.status_code == 413
