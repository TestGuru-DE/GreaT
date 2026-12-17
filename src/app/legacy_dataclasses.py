"""Altes, flaches Datenklassen-System (DataClass) in Datenknoten ueberfuehren.

Die Oberflaeche zeigt nur die Datenknoten (Baum, REQ-4018). Benutzereigene Datenklassen aus
dem alten System waren dort unsichtbar. Sie werden einmalig beim Start als Wurzelknoten
uebernommen (gleichnamiger Knoten wird ergaenzt, nicht verdoppelt). Die alte API bleibt fuer
bestehende Skripte erhalten, ist aber als veraltet markiert.
"""
from __future__ import annotations

from typing import Iterable, Optional

from sqlalchemy.orm import Session

from . import models

STATE_KEY = "legacy_dataclasses_to_nodes_v1"
SOURCE = "dataclass"


def migrate_to_nodes(db: Session, names: Optional[Iterable[str]] = None) -> int:
    """Benutzereigene Datenklassen als Wurzel-Datenknoten anlegen bzw. ergaenzen.

    ``names``: nur diese Datenklassen (z. B. aus einer eingespielten Sicherung).
    Liefert die Anzahl neu angelegter Werte.
    """
    query = db.query(models.DataClass).filter(models.DataClass.is_system.is_(False))
    if names is not None:
        wanted = list({n for n in names if n})
        if not wanted:
            return 0
        query = query.filter(models.DataClass.name.in_(wanted))
    added = 0
    for dc in query.order_by(models.DataClass.id).all():
        node = (db.query(models.DataNode)
                .filter(models.DataNode.parent_id.is_(None), models.DataNode.name == dc.name,
                        models.DataNode.is_system.is_(False))
                .order_by(models.DataNode.id).first())
        if node is None:
            next_root = (db.query(models.DataNode.sort_order)
                         .filter(models.DataNode.parent_id.is_(None))
                         .order_by(models.DataNode.sort_order.desc()).first())
            node = models.DataNode(name=dc.name, parent_id=None, is_system=False, source=SOURCE,
                                   sort_order=(next_root[0] + 1) if next_root else 0)
            db.add(node)
            db.flush()
        rows = db.query(models.DataNodeValue.value, models.DataNodeValue.sort_order) \
            .filter(models.DataNodeValue.node_id == node.id).all()
        existing = {value for value, _ in rows}
        order = max((o or 0 for _, o in rows), default=-1) + 1
        for dcv in sorted(dc.dc_values, key=lambda v: (v.sort_order or 0, v.id)):
            if dcv.value in existing:
                continue
            db.add(models.DataNodeValue(node_id=node.id, value=dcv.value, sort_order=order))
            existing.add(dcv.value)
            order += 1
            added += 1
        db.flush()
    return added


def migrate_once(db: Session) -> bool:
    """Beim Start einmalig ueberfuehren; True, wenn die Ueberfuehrung jetzt lief."""
    if db.get(models.AppState, STATE_KEY) is not None:
        return False
    migrate_to_nodes(db)
    db.add(models.AppState(key=STATE_KEY, value="1"))
    db.commit()
    return True
