"""Sicherung: projektübergreifende Daten (Datenknoten, Datenklassen) genau einmal.

- Export: auf oberster Ebene, nicht in jedem Projekt
- Sicherung ohne Projekt enthält sie trotzdem
- Restore führt Datenknoten zusammen (kein N-faches Anlegen)
- alte Sicherungen (Datenknoten je Projekt) bleiben lesbar
"""
import io
import json
import zipfile


def _make_tree(db):
    from app.models import DataNode, DataNodeValue
    root = DataNode(name="KR-Wurzel", is_system=False, sort_order=0)
    db.add(root)
    db.flush()
    child = DataNode(name="KR-Kind", parent_id=root.id, is_system=False, sort_order=0)
    db.add(child)
    db.flush()
    db.add(DataNodeValue(node_id=root.id, value="a", sort_order=0))
    db.add(DataNodeValue(node_id=child.id, value="b", sort_order=0))
    db.commit()


def _zip(data: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("backup.json", json.dumps(data))
    return buf.getvalue()


def _restore(admin_client, data: dict):
    files = {"file": ("backup.zip", io.BytesIO(_zip(data)), "application/zip")}
    return admin_client.post("/api/backup/restore", files=files, data={"current_password": "testpass123"})


def _count_nodes(db, name):
    from app.models import DataNode
    db.expire_all()
    return db.query(DataNode).filter(DataNode.name == name).count()


def test_export_puts_global_data_once_on_top_level(admin_client, db_session):
    _make_tree(db_session)
    admin_client.post("/api/projects", json={"name": "KR-Projekt-2"})
    r = admin_client.get("/api/backup")
    data = json.loads(zipfile.ZipFile(io.BytesIO(r.content)).read("backup.json"))
    assert len(data["projects"]) >= 2
    names = [n["name"] for n in data["data_nodes"]]
    assert names.count("KR-Wurzel") == 1
    for p in data["projects"]:
        assert p["data_nodes"] == []
        assert p["dataclasses"] == []


def test_export_without_projects_contains_global_data(db_session):
    from app.routers.api_backup import _export_data
    _make_tree(db_session)
    data = _export_data(db_session, project_ids=[], include_global=True)
    assert data["projects"] == []
    assert [n["name"] for n in data["data_nodes"]] == ["KR-Wurzel"]
    assert data["data_nodes"][0]["children"][0]["values"] == ["b"]


def test_project_archive_has_no_global_data(db_session):
    from app.routers.api_backup import _export_data
    _make_tree(db_session)
    data = _export_data(db_session, project_ids=[], include_global=False)
    assert data.get("data_nodes", []) == []
    assert data.get("dataclasses", []) == []


def test_restore_twice_merges_data_nodes(admin_client, db_session):
    _make_tree(db_session)
    r = admin_client.get("/api/backup")
    for _ in range(2):
        files = {"file": ("backup.zip", io.BytesIO(r.content), "application/zip")}
        res = admin_client.post("/api/backup/restore", files=files, data={"current_password": "testpass123"})
        assert res.status_code == 200, res.text
    assert _count_nodes(db_session, "KR-Wurzel") == 1
    assert _count_nodes(db_session, "KR-Kind") == 1
    from app.models import DataNode
    root = db_session.query(DataNode).filter(DataNode.name == "KR-Wurzel").one()
    assert [v.value for v in root.values] == ["a"]


def test_restore_old_backup_with_nodes_per_project_creates_them_once(admin_client, db_session):
    node = {"name": "KR-Alt", "values": ["x"], "children": [{"name": "KR-Alt-Kind", "values": ["y"]}]}
    data = {
        "version": "2.0", "exported_at": "2026-01-01T00:00:00+00:00",
        "projects": [
            {"name": "KR-Alt-P1", "data_nodes": [node]},
            {"name": "KR-Alt-P2", "data_nodes": [node]},
            {"name": "KR-Alt-P3", "data_nodes": [node]},
        ],
    }
    res = _restore(admin_client, data)
    assert res.status_code == 200, res.text
    assert _count_nodes(db_session, "KR-Alt") == 1
    assert _count_nodes(db_session, "KR-Alt-Kind") == 1


def test_restore_merges_new_values_and_children(admin_client, db_session):
    _make_tree(db_session)
    data = {
        "version": "2.0", "exported_at": "2026-01-01T00:00:00+00:00", "projects": [],
        "data_nodes": [{"name": "KR-Wurzel", "values": ["a", "neu"],
                        "children": [{"name": "KR-Neu", "values": []}]}],
    }
    res = _restore(admin_client, data)
    assert res.status_code == 200, res.text
    from app.models import DataNode
    db_session.expire_all()
    root = db_session.query(DataNode).filter(DataNode.name == "KR-Wurzel").one()
    assert sorted(v.value for v in root.values) == ["a", "neu"]
    assert sorted(c.name for c in root.children) == ["KR-Kind", "KR-Neu"]


def test_restore_top_level_dataclasses(admin_client, db_session):
    data = {
        "version": "2.0", "exported_at": "2026-01-01T00:00:00+00:00", "projects": [],
        "dataclasses": [{"name": "KR-DK", "value_type": "text", "values": ["1"]}],
    }
    res = _restore(admin_client, data)
    assert res.status_code == 200, res.text
    from app.models import DataClass
    db_session.expire_all()
    assert db_session.query(DataClass).filter(DataClass.name == "KR-DK").count() == 1
    db_session.delete(db_session.query(DataClass).filter(DataClass.name == "KR-DK").one())
    db_session.commit()
