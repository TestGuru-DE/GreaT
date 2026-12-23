"""
routers/api_dataclasses.py
REQ-2003: Datenklassen – Wiederverwendbare Aequivalenzklassen-Bibliothek.
REQ-4012: BugMagnet-Import.
"""
from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel
import json

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import httpx

from ..database import get_db
from ..project_access import project_access
from ..auth_deps import require_api_capable, require_writer, require_admin
from ..api_types import DbId
from .. import models, schemas
from ..models.auth import User
from ..dataclass_validator import validate_value, DATACLASS_TYPES
from ..upload_limits import read_upload_sync
from ..logging_config import get_logger

# Veraltet: die Oberflaeche nutzt die Datenknoten (/api/datanodes). Benutzereigene Datenklassen
# werden beim Start einmalig dorthin ueberfuehrt (legacy_dataclasses.py).
router = APIRouter(tags=["Datenklassen"], dependencies=[Depends(require_api_capable), Depends(project_access)],
                   deprecated=True)

BUGMAGNET_URL = "https://raw.githubusercontent.com/gojko/bugmagnet/master/template/config.json"


@router.get("/dataclasses", response_model=List[schemas.DataClassRead])
def list_dataclasses(db: Session = Depends(get_db)):
    """REQ-2003: Alle Datenklassen auflisten."""
    return db.query(models.DataClass).order_by(models.DataClass.name).all()


@router.post("/dataclasses", response_model=schemas.DataClassRead, dependencies=[Depends(require_writer)])
def create_dataclass(payload: schemas.DataClassCreate, db: Session = Depends(get_db)):
    """REQ-2003: Neue Datenklasse erstellen."""
    if payload.value_type not in DATACLASS_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Unbekannter Typ '{payload.value_type}'. Erlaubt: {list(DATACLASS_TYPES)}"
        )
    existing = db.query(models.DataClass).filter(models.DataClass.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Datenklasse mit diesem Namen existiert bereits.")
    dc = models.DataClass(
        name=payload.name,
        value_type=payload.value_type,
        description=payload.description,
    )
    db.add(dc)
    db.commit()
    db.refresh(dc)
    return dc


# REQ-2006: Bulk-Delete Datenklassen (VOR /{dcid} registriert um Routing-Konflikte zu vermeiden)
@router.post("/dataclasses/bulk-delete", response_model=schemas.DataclassBulkDeleteResponse, dependencies=[Depends(require_writer)])
def bulk_delete_dataclasses(payload: schemas.DataclassBulkDeleteRequest, db: Session = Depends(get_db)):
    """REQ-2006: Mehrere Datenklassen gleichzeitig loeschen. System-Klassen werden uebersprungen."""
    deleted = 0
    blocked = 0
    for dcid in payload.dataclass_ids:
        dc = db.get(models.DataClass, dcid)
        if not dc:
            continue
        if dc.is_system:
            blocked += 1
            continue
        db.delete(dc)
        deleted += 1
    db.commit()
    return schemas.DataclassBulkDeleteResponse(deleted=deleted, blocked=blocked)


@router.delete("/dataclasses/{dcid}", dependencies=[Depends(require_writer)])
def delete_dataclass(dcid: DbId, db: Session = Depends(get_db)):
    """REQ-2003: Datenklasse loeschen. System-Datenklassen sind geschuetzt (REQ-2005)."""
    dc = db.get(models.DataClass, dcid)
    if not dc:
        raise HTTPException(status_code=404, detail="Datenklasse nicht gefunden")
    if dc.is_system:
        raise HTTPException(status_code=403, detail="System-Datenklassen koennen nicht geloescht werden.")
    db.delete(dc)
    db.commit()
    return {"ok": True, "id": dcid}


@router.get("/dataclasses/{dcid}/values", response_model=List[schemas.DataClassValueRead])
def list_dataclass_values(dcid: DbId, db: Session = Depends(get_db)):
    """REQ-2003: Alle Werte einer Datenklasse auflisten (REQ-4014: sortiert nach sort_order)."""
    dc = db.get(models.DataClass, dcid)
    if not dc:
        raise HTTPException(status_code=404, detail="Datenklasse nicht gefunden")
    return db.query(models.DataClassValue).filter(models.DataClassValue.dataclass_id == dcid).order_by(models.DataClassValue.sort_order, models.DataClassValue.id).all()


@router.post("/dataclasses/{dcid}/values", response_model=schemas.DataClassValueRead, dependencies=[Depends(require_writer)])
def add_dataclass_value(dcid: DbId, payload: schemas.DataClassValueCreate, db: Session = Depends(get_db)):
    """REQ-2003: Wert zu Datenklasse hinzufuegen (mit Typvalidierung)."""
    dc = db.get(models.DataClass, dcid)
    if not dc:
        raise HTTPException(status_code=404, detail="Datenklasse nicht gefunden")
    ok, msg = validate_value(payload.value, dc.value_type)
    if not ok:
        raise HTTPException(status_code=422, detail=msg)
    v = models.DataClassValue(dataclass_id=dcid, value=payload.value)
    db.add(v)
    db.commit()
    db.refresh(v)
    return v


@router.delete("/dataclasses/values/{vid}", dependencies=[Depends(require_writer)])
def delete_dataclass_value(vid: int, db: Session = Depends(get_db)):
    """REQ-2003: Einzelnen Wert aus Datenklasse loeschen."""
    v = db.get(models.DataClassValue, vid)
    if not v:
        raise HTTPException(status_code=404, detail="Wert nicht gefunden.")
    db.delete(v)
    db.commit()
    return {"ok": True, "id": vid}


@router.put("/dataclasses/{dcid}/values/reorder", dependencies=[Depends(require_writer)])
def reorder_dataclass_values(dcid: DbId, payload: dict, db: Session = Depends(get_db)):
    """REQ-4014: Speichert neue Reihenfolge der Werte einer Datenklasse."""
    dc = db.get(models.DataClass, dcid)
    if not dc:
        raise HTTPException(status_code=404, detail="Datenklasse nicht gefunden")
    
    value_ids = payload.get("value_ids", [])
    if not isinstance(value_ids, list):
        raise HTTPException(status_code=400, detail="value_ids must be a list")
    
    for idx, vid in enumerate(value_ids):
        v = db.query(models.DataClassValue).filter(
            models.DataClassValue.id == vid,
            models.DataClassValue.dataclass_id == dcid
        ).first()
        if v:
            v.sort_order = idx
    
    db.commit()
    return {"status": "ok"}


@router.post("/categories/{cid}/apply-dataclass", dependencies=[Depends(require_writer)])
def apply_dataclass_to_category(cid: int, payload: schemas.ApplyDataClassRequest, db: Session = Depends(get_db)):
    """REQ-2003: Alle Werte einer Datenklasse als Kategorie-Werte hinzufuegen."""
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden.")
    dc = db.get(models.DataClass, payload.dataclass_id)
    if not dc:
        raise HTTPException(status_code=404, detail="Datenklasse nicht gefunden")

    # Bereits vorhandene Werte (Duplikate vermeiden)
    existing_vals = {
        v.value for v in db.query(models.Value).filter(models.Value.category_id == cid).all()
    }
    added = 0
    for dcv in dc.dc_values:
        if dcv.value not in existing_vals:
            db.add(models.Value(
                category_id=cid,
                value=dcv.value,
                risk_weight=1,
                vtype=dc.value_type,
            ))
            existing_vals.add(dcv.value)
            added += 1
    db.commit()
    return {"added": added, "dataclass_id": dc.id, "dataclass_name": dc.name}


# REQ-4013: Export/Import User Dataclasses

@router.get("/dataclasses/export-user")
def export_user_dataclasses(db: Session = Depends(get_db)):
    """REQ-4013: Exportiert eigene (nicht-System) Datenklassen als JSON."""
    classes = db.query(models.DataClass).filter(models.DataClass.is_system.is_(False)).order_by(models.DataClass.name).all()
    result = []
    for dc in classes:
        values = db.query(models.DataClassValue).filter(models.DataClassValue.dataclass_id == dc.id).all()
        result.append({
            "name": dc.name,
            "value_type": dc.value_type,
            "description": dc.description,
            "values": [v.value for v in values]
        })
    return JSONResponse(
        content={"version": "1.0", "dataclasses": result},
        headers={"Content-Disposition": "attachment; filename=my-dataclasses.json"}
    )


@router.post("/dataclasses/import-user", dependencies=[Depends(require_writer)])
def import_user_dataclasses(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """REQ-4013: Importiert eigene Datenklassen aus einer JSON-Datei (Merge-Strategie)."""
    content = read_upload_sync(file)
    try:
        data = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Ungültige JSON-Datei") from None
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Die Datei hat nicht das erwartete Format") from None
    
    classes_data = data.get("dataclasses", [])
    if not classes_data:
        # Legacy-Format: direkt dict {name: [values]}
        if isinstance(data, dict) and all(isinstance(v, list) for v in data.values()):
            classes_data = [{"name": k, "values": v} for k, v in data.items()]
    if not isinstance(classes_data, list) or not all(
            isinstance(i, dict) and isinstance(i.get("name", ""), str) and isinstance(i.get("values", []), list)
            for i in classes_data):
        raise HTTPException(status_code=400, detail="Die Datei hat nicht das erwartete Format")

    imported = 0
    for item in classes_data:
        name = item.get("name", "").strip()
        values = item.get("values", [])
        value_type = item.get("value_type", "text")
        description = item.get("description", "")
        
        if not name:
            continue
        
        # Prüfe ob bereits vorhanden
        existing = db.query(models.DataClass).filter(
            models.DataClass.name == name,
            models.DataClass.is_system.is_(False)
        ).first()
        if existing:
            dc = existing
        else:
            dc = models.DataClass(
                name=name, 
                is_system=False, 
                value_type=value_type,
                description=description or None
            )
            db.add(dc)
            db.flush()
        
        # Werte hinzufügen (nur neue)
        existing_vals = {v.value for v in db.query(models.DataClassValue).filter(models.DataClassValue.dataclass_id == dc.id).all()}
        for val in values:
            if isinstance(val, str) and val.strip() and val not in existing_vals:
                db.add(models.DataClassValue(dataclass_id=dc.id, value=val))
        imported += 1
    
    db.commit()
    return {"status": "ok", "imported": imported}


# REQ-4012: BugMagnet-Import Endpoints (deprecated – use /api/datanodes/bugmagnet-* instead)

@router.get("/dataclasses/bugmagnet-status", deprecated=True)
def bugmagnet_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_api_capable),
):
    """REQ-4012: [DEPRECATED] Prueft ob BugMagnet bereits importiert wurde.

    .. deprecated:: Use /api/datanodes/bugmagnet-status instead.
    """
    has_bugmagnet = db.query(models.DataClass).filter(
        models.DataClass.is_system.is_(True)
    ).first() is not None
    return {"imported": has_bugmagnet}


@router.post("/dataclasses/bugmagnet-import", deprecated=True)
def import_bugmagnet(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """REQ-4012: [DEPRECATED] Importiert BugMagnet-Datenklassen von GitHub.

    Loescht bestehende is_system=True Klassen, legt neue an.
    Nur Admin darf BugMagnet importieren.

    .. deprecated:: Use /api/datanodes/bugmagnet-import instead.
    """
    # 1. JSON von GitHub laden
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(BUGMAGNET_URL)
            if r.status_code != 200:
                raise HTTPException(status_code=502, detail="BugMagnet JSON konnte nicht geladen werden")
            data = r.json()
    except httpx.RequestError as e:
        get_logger(__name__).warning("bugmagnet_download_failed", error=str(e))  # Details nur im Log
        raise HTTPException(status_code=502, detail="Fehler beim Download von GitHub") from e

    # 2. Bestehende System-Datenklassen löschen
    existing = db.query(models.DataClass).filter(models.DataClass.is_system.is_(True)).all()
    for dc in existing:
        db.delete(dc)
    db.flush()

    # 3. Neue anlegen
    created = 0
    for category_name, values in data.items():
        if not isinstance(values, list):
            continue
        dc = models.DataClass(
            name=category_name,
            is_system=True,
            value_type="text",
            description="BugMagnet Import",
        )
        db.add(dc)
        db.flush()
        for val in values[:50]:  # Max 50 Werte pro Kategorie
            if isinstance(val, str):
                db.add(models.DataClassValue(dataclass_id=dc.id, value=val))
        created += 1

    db.commit()
    return {"status": "ok", "categories_imported": created, "source": "bugmagnet"}


# ---------------------------------------------------------------------------
# REQ-4021/REQ-4024: Datenklasse aktualisieren mit Optimistic Concurrency + Audit
# ---------------------------------------------------------------------------

class DataClassUpdate(BaseModel):
    name: Optional[str] = None
    value_type: Optional[str] = None
    description: Optional[str] = None
    version: Optional[int] = None


@router.put("/dataclasses/{dcid}", response_model=schemas.DataClassRead)
def update_dataclass(
    dcid: DbId,
    payload: DataClassUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_writer),
):
    """REQ-4021: Datenklasse aktualisieren; Version-Konflikt -> 409."""
    from ..concurrency import update_with_version

    # B-24: System-Datenklassen duerfen nur von Admins geaendert werden
    dc = db.get(models.DataClass, dcid)
    if dc and dc.is_system and current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="System-Datenklassen koennen nur von Admins geaendert werden.",
        )

    update_data = payload.model_dump(exclude={"version"}, exclude_unset=True)
    return update_with_version(
        db=db,
        model=models.DataClass,
        entity_id=dcid,
        client_version=payload.version,
        update_data=update_data,
        current_user_id=current_user.id,
    )
