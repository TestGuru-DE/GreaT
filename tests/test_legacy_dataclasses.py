"""Wertreferenzierung, Phase 0: nur noch eine Quelle fuer Datenklassen.

Die Oberflaeche nutzt die Datenknoten (Baum). Benutzereigene Datenklassen des alten, flachen
Systems werden einmalig in Datenknoten ueberfuehrt; die alte API ist als veraltet markiert.
"""
import io
import json
import zipfile

from app import legacy_dataclasses, models


def _dataclass(db, name, values, is_system=False):
    dc = models.DataClass(name=name, value_type="text", is_system=is_system)
    db.add(dc)
    db.flush()
    for i, v in enumerate(values):
        db.add(models.DataClassValue(dataclass_id=dc.id, value=v, sort_order=i))
    db.commit()
    return dc


def _drop(db, *names):
    for dc in db.query(models.DataClass).filter(models.DataClass.name.in_(names)):
        db.delete(dc)
    db.commit()


def _node(db, name):
    db.expire_all()
    return db.query(models.DataNode).filter(models.DataNode.name == name,
                                            models.DataNode.parent_id.is_(None)).all()


def _node_values(node):
    return [v.value for v in sorted(node.values, key=lambda v: (v.sort_order, v.id))]


def test_user_dataclasses_become_root_data_nodes(db_session):
    _dataclass(db_session, "Alt-Laender", ["DE", "AT", "CH"])
    try:
        legacy_dataclasses.migrate_to_nodes(db_session)
        db_session.commit()
        nodes = _node(db_session, "Alt-Laender")
        assert len(nodes) == 1
        assert _node_values(nodes[0]) == ["DE", "AT", "CH"]
        assert nodes[0].is_system is False
    finally:
        _drop(db_session, "Alt-Laender")


def test_migration_merges_into_existing_node_without_duplicates(db_session):
    _dataclass(db_session, "Alt-Farben", ["rot", "gruen"])
    node = models.DataNode(name="Alt-Farben", parent_id=None, is_system=False)
    db_session.add(node)
    db_session.flush()
    db_session.add(models.DataNodeValue(node_id=node.id, value="rot", sort_order=0))
    db_session.commit()
    try:
        legacy_dataclasses.migrate_to_nodes(db_session)
        legacy_dataclasses.migrate_to_nodes(db_session)
        db_session.commit()
        nodes = _node(db_session, "Alt-Farben")
        assert len(nodes) == 1
        assert _node_values(nodes[0]) == ["rot", "gruen"]
    finally:
        _drop(db_session, "Alt-Farben")


def test_system_dataclasses_are_not_migrated(db_session):
    _dataclass(db_session, "Alt-System", ["x"], is_system=True)
    try:
        legacy_dataclasses.migrate_to_nodes(db_session)
        db_session.commit()
        assert _node(db_session, "Alt-System") == []
    finally:
        _drop(db_session, "Alt-System")


def test_startup_migration_runs_only_once(db_session):
    """Ein spaeter geloeschter Knoten wird beim naechsten Start nicht wieder angelegt."""
    db_session.query(models.AppState).filter(models.AppState.key == legacy_dataclasses.STATE_KEY).delete()
    db_session.commit()
    _dataclass(db_session, "Alt-Einmal", ["1"])
    try:
        assert legacy_dataclasses.migrate_once(db_session) is True
        for n in _node(db_session, "Alt-Einmal"):
            db_session.delete(n)
        db_session.commit()
        assert legacy_dataclasses.migrate_once(db_session) is False
        assert _node(db_session, "Alt-Einmal") == []
    finally:
        _drop(db_session, "Alt-Einmal")


def test_restoring_old_backup_with_dataclasses_shows_them_as_data_nodes(admin_client, db_session):
    data = {"version": "1.12.0", "exported_at": "2026-01-01T00:00:00+00:00", "projects": [],
            "dataclasses": [{"name": "Alt-Sicherung", "value_type": "text", "values": ["a", "b"]}]}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("backup.json", json.dumps(data))
    buf.seek(0)
    files = {"file": ("backup.zip", buf, "application/zip")}
    try:
        r = admin_client.post("/api/backup/restore", files=files, data={"current_password": "testpass123"})
        assert r.status_code == 200, r.text
        nodes = _node(db_session, "Alt-Sicherung")
        assert len(nodes) == 1 and _node_values(nodes[0]) == ["a", "b"]
    finally:
        _drop(db_session, "Alt-Sicherung")


def test_old_dataclass_api_is_marked_deprecated(client):
    spec = client.app.openapi()
    ops = [op for path, item in spec["paths"].items() if path.startswith("/api/dataclasses")
           for op in item.values() if isinstance(op, dict)]
    assert ops, "alte Datenklassen-API nicht gefunden"
    assert all(op.get("deprecated") for op in ops)
