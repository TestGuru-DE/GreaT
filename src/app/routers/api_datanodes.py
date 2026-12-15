"""
REQ-4018: Hierarchische Datenklassen API.
Router für Datenknoten mit Baumstruktur und BugMagnet-Import.
REQ-4021: Optimistic Concurrency Control in PUT/PATCH
"""
from __future__ import annotations

from typing import List, Optional
import json

from fastapi.responses import JSONResponse
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
import httpx

from ..database import get_db
from ..api_types import DbId
from .. import models, schemas
from ..auth_deps import require_writer, require_api_capable, require_admin, get_current_user
from ..models.auth import User
from ..concurrency import update_with_version
from ..datavalidation import validate_parent_id
from ..upload_limits import read_upload
from ..logging_config import get_logger

router = APIRouter(tags=["DataNodes"])

BUGMAGNET_URL = "https://raw.githubusercontent.com/gojko/bugmagnet/master/template/config.json"


def get_node_depth(node: models.DataNode, db: Session) -> int:
    """Berechnet die Tiefe eines Knotens im Baum."""
    depth = 0
    current = node
    while current.parent_id is not None:
        parent = db.get(models.DataNode, current.parent_id)
        if not parent:
            break
        current = parent
        depth += 1
        if depth > 20:  # Safety
            break
    return depth


def get_node_label(node: models.DataNode, db: Session) -> str:
    """Dynamische Bezeichnung: Kategorie/Gruppe/Klasse."""
    has_children = len(node.children) > 0
    if not has_children:
        return "Klasse"
    depth = get_node_depth(node, db)
    if depth == 0:
        return "Kategorie"
    return "Gruppe"


@router.get("/datanodes/bugmagnet-status")
def bugmagnet_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
):
    """REQ-4018: Prueft ob BugMagnet bereits importiert wurde."""
    imported = db.query(models.DataNode).filter(
        models.DataNode.source == "bugmagnet"
    ).first() is not None
    return {"imported": imported}


@router.post("/datanodes/bugmagnet-import")
async def import_bugmagnet(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    REQ-4018: Importiert BugMagnet vollständig als Baum.
    Unterstützt alle 4 Ebenen und Mischknoten.
    BLOCKER: Nur Admin darf BugMagnet importieren.
    """
    # 1. JSON von GitHub laden
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(BUGMAGNET_URL)
            if r.status_code != 200:
                raise HTTPException(502, "BugMagnet JSON konnte nicht geladen werden")
            data = r.json()
    except httpx.RequestError as e:
        get_logger(__name__).warning("bugmagnet_download_failed", error=str(e))  # Details nur im Log
        raise HTTPException(502, "Fehler beim Download von GitHub")
    
    # 2. Alle bisherigen BugMagnet-Knoten löschen
    existing = db.query(models.DataNode).filter(
        models.DataNode.source == "bugmagnet",
        models.DataNode.parent_id == None
    ).all()
    for node in existing:
        db.delete(node)
    db.flush()
    
    # 3. Neu importieren
    _import_node_recursive(data, None, db, is_system=True, source="bugmagnet")
    db.commit()
    
    count = db.query(models.DataNode).filter(models.DataNode.source == "bugmagnet").count()
    return {"status": "ok", "nodes_created": count}


@router.get("/datanodes", response_model=List[schemas.DataNodeRead])
def list_root_nodes(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
):
    """REQ-4018: Alle Wurzelknoten (parent_id=None)."""
    return db.query(models.DataNode).filter(
        models.DataNode.parent_id == None
    ).order_by(models.DataNode.sort_order, models.DataNode.name).all()


@router.get("/datanodes/tree", response_model=List[schemas.DataNodeRead])
def get_full_tree(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
):
    """REQ-4018: Vollständiger Baum (für Frontend-Tree-View)."""
    return db.query(models.DataNode).filter(
        models.DataNode.parent_id == None
    ).order_by(models.DataNode.sort_order, models.DataNode.name).all()


# REQ-4013: Export/Import User DataNodes (hierarchisch)
# Die Routen stehen vor /datanodes/{node_id}, sonst faengt der Pfadparameter "export-user" ab.

# Grenzen fuer den Import eigener Datenknoten (Verschachtelung und Anzahl)
MAX_IMPORT_DEPTH = 20
MAX_IMPORT_NODES = 5000


def _node_to_dict(node) -> dict:
    """Rekursiv einen DataNode in ein serialisierbares Dict umwandeln."""
    return {
        "name": node.name,
        "values": [v.value for v in sorted(node.values, key=lambda x: x.sort_order)],
        "children": [_node_to_dict(c) for c in sorted(node.children, key=lambda x: x.sort_order)]
    }


@router.get("/datanodes/export-user")
def export_user_datanodes(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
):
    """REQ-4013: Exportiert eigene (nicht-System) DataNodes als JSON."""
    roots = db.query(models.DataNode).filter(
        models.DataNode.is_system == False,  # noqa: E712
        models.DataNode.parent_id == None  # noqa: E711
    ).order_by(models.DataNode.sort_order, models.DataNode.name).all()

    result = [_node_to_dict(node) for node in roots]
    return JSONResponse(
        content={"version": "2.0", "datanodes": result},
        headers={"Content-Disposition": "attachment; filename=my-dataclasses.json"}
    )


def _invalid_import() -> HTTPException:
    return HTTPException(status_code=400, detail="Die Datei hat nicht das erwartete Format")


def _check_import_item(item, depth: int, counter: list) -> None:
    """Struktur eines Import-Knotens pruefen (Typen, Tiefe, Anzahl), bevor etwas gespeichert wird."""
    if not isinstance(item, dict):
        raise _invalid_import()
    if depth > MAX_IMPORT_DEPTH:
        raise HTTPException(status_code=400, detail="Die Datei ist zu tief verschachtelt")
    counter[0] += 1
    if counter[0] > MAX_IMPORT_NODES:
        raise HTTPException(status_code=400, detail="Die Datei enthaelt zu viele Knoten")
    name = item.get("name", "")
    values = item.get("values", [])
    children = item.get("children", [])
    if not isinstance(name, str) or not isinstance(values, list) or not isinstance(children, list):
        raise _invalid_import()
    for child in children:
        _check_import_item(child, depth + 1, counter)


def _import_values(db: Session, node: models.DataNode, values: list) -> None:
    existing_vals = {v.value for v in node.values}
    for val in values:
        if isinstance(val, str) and val.strip() and val not in existing_vals:
            db.add(models.DataNodeValue(node_id=node.id, value=val))
            existing_vals.add(val)


def _import_node_from_dict(data: dict, parent_id, db: Session):
    """Rekursiv einen Knoten aus Dict importieren (Merge mit gleichnamigen eigenen Knoten)."""
    name = data.get("name", "").strip()
    if not name:
        return
    existing = db.query(models.DataNode).filter(
        models.DataNode.name == name,
        models.DataNode.parent_id == parent_id,
        models.DataNode.is_system == False  # noqa: E712
    ).first()
    if existing:
        node = existing
    else:
        node = models.DataNode(name=name, parent_id=parent_id, is_system=False)
        db.add(node)
        db.flush()
    _import_values(db, node, data.get("values", []))
    for child in data.get("children", []):
        _import_node_from_dict(child, node.id, db)


@router.post("/datanodes/import-user")
async def import_user_datanodes(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    """REQ-4013: Importiert eigene DataNodes aus einer JSON-Datei (Merge-Strategie)."""
    content = await read_upload(file)
    try:
        data = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Ungueltige JSON-Datei")
    if not isinstance(data, dict):
        raise _invalid_import()

    # Neues Format v2.0: {"datanodes": [...]}; altes Format v1.0: {"dataclasses": [...]};
    # Legacy: {name: [values]}
    if data.get("datanodes"):
        items = data["datanodes"]
    elif data.get("dataclasses"):
        items = data["dataclasses"]
    else:
        items = [{"name": k, "values": v} for k, v in data.items()
                 if isinstance(v, list) and k not in ("datanodes", "dataclasses")]
    if not isinstance(items, list):
        raise _invalid_import()
    counter = [0]
    for item in items:
        _check_import_item(item, 1, counter)

    imported = 0
    for item in items:
        if item.get("name", "").strip():
            _import_node_from_dict(item, None, db)
            imported += 1
    db.commit()
    return {"status": "ok", "imported": imported}


def _ensure_editable(node: Optional[models.DataNode], user: User) -> None:
    """Knoten des System-Katalogs (z. B. BugMagnet) aendern nur Admins (wie System-Datenklassen)."""
    if node is not None and node.is_system and user.role != "admin":
        raise HTTPException(status_code=403, detail="System-Knoten koennen nur von Admins geaendert werden")


@router.get("/datanodes/{node_id}", response_model=schemas.DataNodeRead)
def get_node(
    node_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
):
    """REQ-4018: Einzelnen Knoten mit Kindern und Werten laden."""
    node = db.get(models.DataNode, node_id)
    if not node:
        raise HTTPException(404, "Knoten nicht gefunden")
    return node


@router.post("/datanodes", response_model=schemas.DataNodeRead)
def create_node(
    data: schemas.DataNodeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    """REQ-4018: Neuen Knoten erstellen."""
    # B-09: parent_id-Validierung vor dem Speichern
    if data.parent_id is not None:
        parent = db.get(models.DataNode, data.parent_id)
        if not parent:
            raise HTTPException(
                status_code=404,
                detail="Elternknoten nicht gefunden",
            )
        _ensure_editable(parent, current_user)

    # B-24: Client darf is_system und source nicht setzen
    node = models.DataNode(
        name=data.name,
        parent_id=data.parent_id,
        sort_order=data.sort_order,
        is_system=False,
        source=None,
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


@router.put("/datanodes/{node_id}", response_model=schemas.DataNodeRead)
def update_node(
    node_id: DbId,
    data: schemas.DataNodeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    """REQ-4018: Knoten aktualisieren mit Concurrency-Support."""
    update_data = data.model_dump(exclude={"version"}, exclude_unset=True)
    _ensure_editable(db.get(models.DataNode, node_id), current_user)

    # B-09: parent_id-Validierung VOR dem commit
    if "parent_id" in update_data:
        validate_parent_id(db, node_id, update_data["parent_id"])
        if update_data["parent_id"] is not None:
            _ensure_editable(db.get(models.DataNode, update_data["parent_id"]), current_user)

    result = update_with_version(
        db=db,
        model=models.DataNode,
        entity_id=node_id,
        client_version=data.version,
        update_data=update_data,
        current_user_id=current_user.id,
    )
    return result


@router.delete("/datanodes/{node_id}")
def delete_node(
    node_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    """REQ-4018: Knoten löschen (cascade)."""
    node = db.get(models.DataNode, node_id)
    if not node:
        raise HTTPException(404, "Knoten nicht gefunden")
    _ensure_editable(node, current_user)
    db.delete(node)
    db.commit()
    return {"status": "ok"}


@router.post("/datanodes/{node_id}/values", response_model=schemas.DataNodeValueRead)
def add_value(
    node_id: DbId,
    data: schemas.DataNodeValueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    """REQ-4018: Wert zu Knoten hinzufügen."""
    node = db.get(models.DataNode, node_id)
    if not node:
        raise HTTPException(404, "Knoten nicht gefunden")
    _ensure_editable(node, current_user)
    val = models.DataNodeValue(node_id=node_id, **data.model_dump())
    db.add(val)
    db.commit()
    db.refresh(val)
    return val


@router.delete("/datanodes/{node_id}/values/{value_id}")
def delete_value(
    node_id: DbId,
    value_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_writer),
):
    """REQ-4018: Wert von Knoten löschen."""
    val = db.get(models.DataNodeValue, value_id)
    if not val or val.node_id != node_id:
        raise HTTPException(404, "Wert nicht gefunden")
    _ensure_editable(db.get(models.DataNode, node_id), current_user)
    db.delete(val)
    db.commit()
    return {"status": "ok"}


def _import_node_recursive(
    data, 
    parent_id: Optional[int], 
    db: Session, 
    is_system: bool = True, 
    sort_order: int = 0,
    source: str = "bugmagnet"
):
    """
    REQ-4018: Rekursiver Import: Objekte → Knoten, Arrays → Werte, Strings → Einzelwert.
    Unterstützt Mischknoten (gleichzeitig Kinder und direkte Werte).
    """
    if isinstance(data, dict):
        # Dict → jeder Key wird ein Knoten
        for idx, (key, value) in enumerate(data.items()):
            node = models.DataNode(
                name=key,
                parent_id=parent_id,
                is_system=is_system,
                source=source,
                sort_order=idx,
            )
            db.add(node)
            db.flush()
            # Rekursiv die Werte des Knotens verarbeiten
            _import_node_recursive(value, node.id, db, is_system, 0, source)
    elif isinstance(data, list):
        # Liste → jedes Element als Wert oder Kindknoten
        for idx, item in enumerate(data):
            if isinstance(item, str):
                # String → direkter Wert
                db.add(models.DataNodeValue(node_id=parent_id, value=item, sort_order=idx))
            elif isinstance(item, dict):
                # Objekt in Liste → Kindknoten für jedes Key-Value-Pair
                for k, v in item.items():
                    node = models.DataNode(
                        name=k, 
                        parent_id=parent_id, 
                        is_system=is_system, 
                        source=source,
                        sort_order=idx
                    )
                    db.add(node)
                    db.flush()
                    _import_node_recursive(v, node.id, db, is_system, 0, source)
            else:
                # Andere Typen (Zahlen, Booleans) als String-Wert
                db.add(models.DataNodeValue(
                    node_id=parent_id, 
                    value=str(item), 
                    sort_order=idx
                ))
    elif isinstance(data, str):
        # Einzelner String → direkter Wert
        db.add(models.DataNodeValue(node_id=parent_id, value=data, sort_order=0))
    elif data is not None:
        # Zahlen, Booleans etc. als String
        db.add(models.DataNodeValue(
            node_id=parent_id, 
            value=str(data), 
            sort_order=0
        ))
