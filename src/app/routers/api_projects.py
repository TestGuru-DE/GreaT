"""
routers/api_projects.py - G.R.E.A.T. REST-API fuer Projekte, Kategorien, Werte und Strategien.
REQ-1206: DELETE-Endpunkte
REQ-1209: Reorder-Endpunkt fuer Kategorien
REQ-1213: Rename-Endpunkte
"""
import json
import threading
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field as PydanticField, field_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..oracle import invalidate_referencing as invalidate_oracle_rules
from ..database import get_db
from ..project_access import (accessible_project_ids, can_write, ensure_example_admin, grant, hide_example_for,
                              project_access)
from ..name_validation import find_project_by_name
from ..name_validation import reject_control_chars  # BUG A-02
from ..auth_deps import require_api_capable, require_writer
from ..api_types import DbId
from .. import generation_restore, generation_snapshot, models, schemas
from ..logging_config import get_logger
from ..models.auth import User
from combinatorics.boundary_value import generate_bva_values, BVAError

router = APIRouter(tags=["API"], dependencies=[Depends(require_api_capable), Depends(project_access)])
log = get_logger(__name__)


def _generation_params(g: "models.Generation") -> Optional[dict]:
    """Gespeicherte Generierungsparameter; None bei aelteren oder unlesbaren Eintraegen."""
    if not g.params_json:
        return None
    try:
        data = json.loads(g.params_json)
    except (TypeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _generation_display_name(g: "models.Generation") -> str:
    """Gibt den gespeicherten Namen zurueck oder generiert einen Default-Namen."""
    if g.name:
        return g.name
    date_str = g.created_at.strftime("%d.%m.%Y")
    # tc_count nicht hier verfuegbar – wird vom Aufrufer hinzugefuegt wenn noetig
    return f"#{g.id} \u2013 {g.strategy} ({date_str})"


@router.get("/strategies", response_model=List[str])
def list_strategies() -> List[str]:
    return ["all", "each", "linear", "pairwise", "risk_based", "t_wise", "mcdc"]  # REQ-3039, REQ-3044


# ---------------------------------------------------------------------------
# Projekte
# ---------------------------------------------------------------------------

@router.get("/projects", response_model=List[schemas.ProjectRead])
def list_projects(
    db: Session = Depends(get_db),
    current_user=Depends(require_api_capable),
    name: Optional[str] = None,  # REQ-6012: Komfort-Endpunkt fuer Pipelines
    archived: bool = False,  # True: nur archivierte Projekte
):
    """Alle Projekte listen. Projektbezogene Sichtbarkeit folgt mit REQ-4023.

    REQ-6012: Optionaler name-Parameter fuer exakte Suche (Groß-/Kleinschreibung egal).
    """
    query = db.query(models.Project)
    if name:
        match = find_project_by_name(db, name)
        query = query.filter(models.Project.id == (match.id if match else -1))
    elif archived:
        query = query.filter(models.Project.archived_at.isnot(None))
    else:
        query = query.filter(models.Project.archived_at.is_(None))
    # Projektfreigaben: Nicht-Admins sehen nur freigegebene Projekte
    allowed = accessible_project_ids(db, current_user)
    if allowed is not None:
        query = query.filter(models.Project.id.in_(allowed or {-1}))
    return query.order_by(models.Project.id).all()


@router.post("/projects", response_model=schemas.ProjectRead, dependencies=[Depends(require_writer)])
def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db),
                   current_user=Depends(require_writer)):
    exists = find_project_by_name(db, payload.name)
    if exists:
        raise HTTPException(status_code=409, detail=f"Ein Projekt mit dem Namen '{payload.name}' existiert bereits.")
    p = models.Project(name=payload.name)
    db.add(p)
    db.flush()
    grant(db, p.id, current_user.id, "editor")  # Ersteller erhaelt die Freigabe
    db.commit()
    db.refresh(p)
    return p


@router.delete("/projects/{pid}", dependencies=[Depends(require_writer)])
def delete_project(pid: DbId, db: Session = Depends(get_db), force: bool = False,
                   current_user=Depends(require_writer)):
    """REQ-1206: Projekt loeschen. force=true ignoriert Generierungen.

    Beispielprojekte loescht nur ein Admin; fuer alle anderen verschwindet das Beispiel nur aus der eigenen Liste.
    """
    from ..services import delete_project as svc_delete_project
    if hide_example_for(db, pid, current_user):
        db.commit()
        return {"ok": True, "id": pid}
    svc_delete_project(db, pid, force=force)
    return {"ok": True, "id": pid}


# ---------------------------------------------------------------------------
# Archivieren (Rechte wie beim Loeschen)
# ---------------------------------------------------------------------------

def _writable_project(db: Session, pid: int, user) -> "models.Project":
    project = db.get(models.Project, pid)
    if project is None:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    if not can_write(db, pid, user):
        raise HTTPException(status_code=403, detail="Keine Schreibfreigabe fuer dieses Projekt")
    return project


@router.post("/projects/{pid}/archive", response_model=schemas.ProjectRead)
def archive_project(pid: DbId, db: Session = Depends(get_db), current_user=Depends(require_writer)):
    """Projekt archivieren: aus der Projektliste ausgeblendet und schreibgeschuetzt."""
    from ..project_archive import set_archived
    project = _writable_project(db, pid, current_user)
    ensure_example_admin(db, pid, current_user)
    if project.archived_at is None:
        set_archived(project, True)
        db.commit()
        db.refresh(project)
    return project


@router.post("/projects/{pid}/unarchive", response_model=schemas.ProjectRead)
def unarchive_project(pid: DbId, db: Session = Depends(get_db), current_user=Depends(require_writer)):
    """Archiviertes Projekt wiederherstellen."""
    from ..project_archive import set_archived
    project = _writable_project(db, pid, current_user)
    if project.archived_at is not None:
        set_archived(project, False)
        db.commit()
        db.refresh(project)
    return project


@router.get("/projects/{pid}/archive-file")
def download_project_archive(pid: DbId, db: Session = Depends(get_db), current_user=Depends(require_writer)):
    """Vollstaendige Archivdatei eines Projekts (auch fuer archivierte Projekte)."""
    from ..export_utils import content_disposition
    from ..project_archive import archive_filename, build_project_archive
    project = _writable_project(db, pid, current_user)
    return Response(
        content=build_project_archive(db, project),
        media_type="application/zip",
        headers={"Content-Disposition": content_disposition(archive_filename(project.name))},
    )


@router.post("/projects/import-archive")
def import_project_archive(file: UploadFile = File(...), db: Session = Depends(get_db),
                                 current_user=Depends(require_writer)):
    """Archivdatei einlesen; das Projekt wird als aktives Projekt angelegt (bei gleichem Namen umbenannt)."""
    from ..config import GREAT_MAX_BACKUP_MB
    from ..project_archive import import_project_archive as do_import
    max_bytes = GREAT_MAX_BACKUP_MB * 1024 * 1024
    if file.size and file.size > max_bytes:
        raise HTTPException(status_code=413, detail=f"Datei zu gross. Maximum: {GREAT_MAX_BACKUP_MB} MB.")
    content = file.file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"Datei zu gross. Maximum: {GREAT_MAX_BACKUP_MB} MB.")
    try:
        project, renamed = do_import(db, content, max_bytes)
        grant(db, project.id, current_user.id, "editor")
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Die Datei ist kein Projektarchiv") from None
    return {"projectId": project.id, "projectName": project.name, "renamed": renamed}


# ---------------------------------------------------------------------------
# Kategorien
# ---------------------------------------------------------------------------

@router.get("/projects/{pid}/categories", response_model=List[schemas.CategoryRead])
def list_categories(pid: DbId, db: Session = Depends(get_db)):
    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    return (
        db.query(models.Category)
        .filter(models.Category.project_id == pid)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )


@router.post("/projects/{pid}/categories", response_model=schemas.CategoryRead, dependencies=[Depends(require_writer)])
def create_category(pid: DbId, payload: schemas.CategoryCreate, db: Session = Depends(get_db)):
    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    exists = db.query(models.Category).filter(
        models.Category.project_id == pid,
        func.lower(models.Category.name) == payload.name.lower()
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail=f"Eine Kategorie mit dem Namen '{payload.name}' existiert in diesem Projekt bereits.")
    c = models.Category(
        project_id=pid,
        name=payload.name,
        order_index=payload.order_index,
        is_result=payload.is_result,  # REQ-4016
        category_type=payload.category_type,  # REQ-5002
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def _invalidate_referencing_constraints(
    db: Session, project_id: int, force: bool, category_id=None, value_ids=None
) -> list[str]:
    """BUG K-02 / REQ-6001 AK-10: Betroffene Constraints vor dem Loeschen melden.

    Ohne force: 409 mit den Namen der betroffenen Constraints (Hinweis vorab).
    Mit force: Constraints werden als ungueltig markiert (nicht geloescht).
    """
    from ..constraints.references import referencing_constraints

    affected = referencing_constraints(db, project_id, category_id=category_id, value_ids=value_ids)
    names = [c.name for c in affected]
    if affected and not force:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "constraint_reference",
                "detail": "Constraints verweisen auf diesen Eintrag: " + ", ".join(names)
                          + ". Beim Loeschen werden sie als ungueltig markiert.",
                "constraints": names,
            },
        )
    for c in affected:
        c.is_valid = False
    return names


@router.delete("/categories/{cid}", dependencies=[Depends(require_writer)])
def delete_category(cid: DbId, force: bool = False, db: Session = Depends(get_db)):
    """REQ-1206: Kategorie loeschen. REQ-6001 AK-10: betroffene Constraints siehe oben."""
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    invalidated = _invalidate_referencing_constraints(
        db, cat.project_id, force, category_id=cid, value_ids=[v.id for v in cat.values])
    # Orakel-Regeln, deren Bedingung die Kategorie prueft, werden ungueltig; Regeln mit dieser
    # Ergebniskategorie entfallen mit ihr (ON DELETE CASCADE).
    invalidate_oracle_rules(db, cat.project_id, category_id=cid, value_ids=[v.id for v in cat.values])
    db.query(models.OracleRule).filter(models.OracleRule.result_category_id == cid).delete(
        synchronize_session=False)
    # B-18: TestCaseValue-Referenzen auf NULL setzen (nicht CASCADE-Loeschen)
    db.query(models.TestCaseValue).filter(
        models.TestCaseValue.category_id == cid
    ).update(
        {models.TestCaseValue.category_id: None},
        synchronize_session=False
    )
    db.delete(cat)
    db.commit()
    return {"ok": True, "id": cid, "invalidated_constraints": invalidated}


class RenameCategory(BaseModel):
    name: str = PydanticField(min_length=1, max_length=200)
    # REQ-4021: bekannter Stand; weicht er ab, hat jemand anderes die Kategorie geaendert -> 409
    version: Optional[int] = None

    @field_validator("name")
    @classmethod
    def _no_control_chars(cls, v: str) -> str:
        return reject_control_chars(v)  # BUG A-02


class UpdateCategoryProperties(BaseModel):  # REQ-4016 / REQ-5002
    is_result: Optional[bool] = None
    category_type: Optional[str] = None
    risk_weight: Optional[int] = PydanticField(default=None, ge=1, le=10)  # Kategoriegewicht

    @field_validator("category_type")
    @classmethod
    def _check_type(cls, v):
        if v is not None and v not in schemas.VALID_CATEGORY_TYPES:
            raise ValueError("category_type muss standard, cause oder effect sein.")
        return v


class ReorderRequest(BaseModel):
    order: List[int]



def _stamp_audit(entity, current_user) -> None:
    """REQ-4024: Audit-Trail (last_modified_by / last_modified_at) setzen."""
    from datetime import datetime, timezone
    entity.last_modified_by = current_user.id
    entity.last_modified_at = datetime.now(timezone.utc)


@router.patch("/categories/{cid}/rename", response_model=schemas.CategoryRead, dependencies=[Depends(require_writer)])
def rename_category(cid: DbId, payload: RenameCategory, db: Session = Depends(get_db), current_user=Depends(require_writer)):
    """REQ-1213: Kategorie umbenennen."""
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    # Duplikatpruefung (casefold, gleiche Kategorie ausschliessen)
    exists = db.query(models.Category).filter(
        models.Category.id != cid,
        models.Category.project_id == cat.project_id,
        func.lower(models.Category.name) == payload.name.lower()
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail=f"Eine Kategorie mit dem Namen '{payload.name}' existiert in diesem Projekt bereits.")
    from ..concurrency import check_version
    check_version(db, models.Category, cid, payload.version)  # Konflikt -> 409, sonst Version + 1
    cat.name = payload.name
    _stamp_audit(cat, current_user)
    db.commit()
    db.refresh(cat)
    return cat


@router.patch("/categories/{cid}/properties", response_model=schemas.CategoryRead, dependencies=[Depends(require_writer)])
def update_category_properties(cid: DbId, payload: UpdateCategoryProperties, db: Session = Depends(get_db)):
    """REQ-4016: Kategorie-Eigenschaften aktualisieren (z.B. is_result)."""
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    if payload.is_result is not None:
        cat.is_result = payload.is_result
    if payload.category_type is not None:
        cat.category_type = payload.category_type
    if payload.risk_weight is not None:
        cat.risk_weight = payload.risk_weight
    db.commit()
    db.refresh(cat)
    return cat


@router.patch("/projects/{pid}/categories/reorder", dependencies=[Depends(require_writer)])
def reorder_categories(pid: DbId, payload: ReorderRequest, db: Session = Depends(get_db)):
    """REQ-1209: Kategorien-Reihenfolge aendern."""
    for idx, cid in enumerate(payload.order):
        cat = db.get(models.Category, cid)
        if cat and cat.project_id == pid:
            cat.order_index = idx
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Werte
# ---------------------------------------------------------------------------

@router.get("/categories/{cid}/values", response_model=List[schemas.ValueRead])
def list_values(cid: DbId, db: Session = Depends(get_db)):
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    return db.query(models.Value).filter(models.Value.category_id == cid).order_by(models.Value.order_index, models.Value.id).all()


# Duplikatpruefung und Einfuegen von Werten nacheinander: gleichzeitige Anfragen mit demselben
# Wert duerfen keine Dubletten erzeugen (Pruefen und Speichern bilden einen kritischen Abschnitt).
_VALUE_WRITE_LOCK = threading.Lock()


@router.post("/categories/{cid}/values", response_model=schemas.ValueRead, dependencies=[Depends(require_writer)])
def create_value(cid: DbId, payload: schemas.ValueCreate, db: Session = Depends(get_db)):
    with _VALUE_WRITE_LOCK:
        return _create_value(cid, payload, db)


def _create_value(cid: int, payload: schemas.ValueCreate, db: Session):
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    exists = db.query(models.Value).filter(
        models.Value.category_id == cid,
        models.Value.value == payload.value
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail=f"Ein Wert '{payload.value}' existiert in dieser Kategorie bereits.")
    # REQ-3008: Erster Wert einer Kategorie ist automatisch Default
    existing_count = db.query(models.Value).filter(models.Value.category_id == cid).count()
    # REQ-6006: neue Werte am Ende einordnen (Reihenfolge per Ziehen aenderbar)
    max_order = db.query(func.max(models.Value.order_index)).filter(models.Value.category_id == cid).scalar()
    v = models.Value(
        category_id=cid,
        value=payload.value,
        risk_weight=payload.risk_weight,
        is_default=(existing_count == 0),
        order_index=(max_order + 1) if existing_count else 0,
    )
    db.add(v)
    db.commit()
    db.refresh(v)
    return v


@router.patch("/categories/{cid}/values/reorder", dependencies=[Depends(require_writer)])
def reorder_values(cid: DbId, payload: ReorderRequest, db: Session = Depends(get_db)):
    """REQ-6006 / BUG C-17: Reihenfolge der Werte (Klassen) aendern.

    order: alle Wert-IDs der Kategorie in neuer Reihenfolge. Fremde IDs -> 422.
    """
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    values = {v.id: v for v in db.query(models.Value).filter(models.Value.category_id == cid)}
    if set(payload.order) != set(values) or len(payload.order) != len(values):
        raise HTTPException(status_code=422, detail="order muss genau alle Werte der Kategorie enthalten")
    for idx, vid in enumerate(payload.order):
        values[vid].order_index = idx
    db.commit()
    return {"ok": True}


@router.delete("/values/{vid}", dependencies=[Depends(require_writer)])
def delete_value(vid: int, force: bool = False, db: Session = Depends(get_db)):
    """REQ-1206: Wert loeschen. B-19: Regeln die diesen Wert referenzieren mitloeschen.

    REQ-6001 AK-10: Constraints werden nicht geloescht, sondern als ungueltig markiert
    (erst nach Bestaetigung per force=true).
    """
    val = db.get(models.Value, vid)
    if not val:
        raise HTTPException(status_code=404, detail="Wert nicht gefunden")
    invalidated = _invalidate_referencing_constraints(
        db, val.category.project_id, force, value_ids=[vid])
    _delete_value_and_rules(db, val)
    db.commit()
    return {"ok": True, "id": vid, "invalidated_constraints": invalidated}


def _delete_value_and_rules(db: Session, val: models.Value) -> None:
    """Wert loeschen samt Regeln, die ihn verwenden; Orakel-Regeln werden ungueltig."""
    cid = val.category_id
    vid = val.id
    invalidate_oracle_rules(db, val.category.project_id, value_ids=[vid])  # Orakel-Regeln
    # B-19: Regeln die diesen Wert referenzieren (als if_value oder then_value) mitloeschen
    rules_to_delete = db.query(models.Rule).filter(
        models.Rule.project_id == val.category.project_id,
        (
            (models.Rule.if_category_id == cid) & (models.Rule.if_value == val.value)
        ) | (
            (models.Rule.then_category_id == cid) & (models.Rule.then_value == val.value)
        )
    ).all()
    for r in rules_to_delete:
        db.delete(r)
    db.delete(val)
    db.flush()


def _project_values(db: Session, pid: int, ids: List[int]) -> List[models.Value]:
    """Werte eines Projekts in der angefragten Reihenfolge; 404, wenn einer fehlt oder fremd ist."""
    if not db.get(models.Project, pid):
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    found = {v.id: v for v in db.query(models.Value).join(models.Category)
             .filter(models.Category.project_id == pid, models.Value.id.in_(set(ids)))}
    missing = [i for i in ids if i not in found]
    if missing:
        raise HTTPException(status_code=404, detail="Wert nicht gefunden")
    return [found[i] for i in dict.fromkeys(ids)]


@router.post("/categories/{cid}/values/bulk", status_code=201, response_model=schemas.ValueBulkCreateResult,
             dependencies=[Depends(require_writer)])
def create_values_bulk(cid: DbId, payload: schemas.ValueBulkCreate, db: Session = Depends(get_db)):
    """Massenbearbeitung: Werteliste anlegen. Leere Eintraege werden ignoriert; vorhandene und
    doppelte Werte werden uebersprungen und in skipped gemeldet."""
    with _VALUE_WRITE_LOCK:
        return _create_values_bulk(cid, payload, db)


def _create_values_bulk(cid: int, payload: schemas.ValueBulkCreate, db: Session):
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    existing = {v.value for v in cat.values}
    count = len(existing)
    max_order = db.query(func.max(models.Value.order_index)).filter(models.Value.category_id == cid).scalar()
    order = (max_order + 1) if count else 0
    created, skipped = [], []
    for raw in payload.values:
        text = (raw or "").strip()
        if not text:
            continue
        if len(text) > 500:
            raise HTTPException(status_code=422, detail="Wert darf maximal 500 Zeichen haben.")
        if text in existing:
            skipped.append(text)
            continue
        v = models.Value(category_id=cid, value=text, risk_weight=1,
                         is_default=(count == 0), order_index=order)
        db.add(v)
        created.append(v)
        existing.add(text)
        count += 1
        order += 1
    db.commit()
    for v in created:
        db.refresh(v)
    return {"created": created, "skipped": skipped}


@router.patch("/projects/{pid}/values/properties", response_model=List[schemas.ValueRead],
              dependencies=[Depends(require_writer)])
def update_values_bulk(pid: DbId, payload: schemas.ValueBulkProperties, db: Session = Depends(get_db),
                       current_user=Depends(require_writer)):
    """Massenbearbeitung: Risiko und Fehlerwert fuer mehrere Werte in einem Schritt."""
    vals = _project_values(db, pid, [i.id for i in payload.items])
    by_id = {v.id: v for v in vals}
    for item in payload.items:
        val = by_id[item.id]
        if item.risk_weight is not None:
            val.risk_weight = item.risk_weight
        if item.allowed is not None:
            val.allowed = item.allowed
        _stamp_audit(val, current_user)
    db.commit()
    for v in vals:
        db.refresh(v)
    return vals


@router.post("/projects/{pid}/values/delete", dependencies=[Depends(require_writer)])
def delete_values_bulk(pid: DbId, payload: schemas.ValueBulkDelete, db: Session = Depends(get_db)):
    """Massenbearbeitung: mehrere Werte loeschen. Verweisende Constraints wie beim einzelnen
    Loeschen: ohne force 409 mit Namen, mit force werden sie als ungueltig markiert."""
    vals = _project_values(db, pid, payload.value_ids)
    invalidated = _invalidate_referencing_constraints(db, pid, payload.force, value_ids=[v.id for v in vals])
    ids = [v.id for v in vals]
    # Unterklassen zuerst, damit ein mitgeloeschter Oberwert sie nicht vorher entfernt
    depth = {}
    for v in vals:
        d, p = 0, v.parent_value
        while p is not None:
            d, p = d + 1, p.parent_value
        depth[v.id] = d
    for v in sorted(vals, key=lambda x: -depth[x.id]):
        if db.get(models.Value, v.id) is not None:
            _delete_value_and_rules(db, v)
    db.commit()
    return {"ok": True, "deleted": ids, "invalidated_constraints": invalidated}


class RenameValue(BaseModel):
    value: str = PydanticField(min_length=1, max_length=500)


@router.patch("/values/{vid}/rename", response_model=schemas.ValueRead, dependencies=[Depends(require_writer)])
def rename_value(vid: int, payload: RenameValue, db: Session = Depends(get_db), current_user=Depends(require_writer)):
    """REQ-1213: Wert umbenennen. B-19: Regeln die diesen Wert referenzieren aktualisieren."""
    val = db.get(models.Value, vid)
    if not val:
        raise HTTPException(status_code=404, detail="Wert nicht gefunden")
    exists = db.query(models.Value).filter(
        models.Value.id != vid,
        models.Value.category_id == val.category_id,
        models.Value.value == payload.value
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail=f"Ein Wert '{payload.value}' existiert in dieser Kategorie bereits.")
    cid = val.category_id
    old_value = val.value
    val.value = payload.value
    _stamp_audit(val, current_user)
    # B-19: Regeln die diesen Wert referenzieren aktualisieren
    if old_value != payload.value:
        # if_value aktualisieren
        db.query(models.Rule).filter(
            models.Rule.if_category_id == cid,
            models.Rule.if_value == old_value
        ).update({"if_value": payload.value}, synchronize_session=False)
        # then_value aktualisieren
        db.query(models.Rule).filter(
            models.Rule.then_category_id == cid,
            models.Rule.then_value == old_value
        ).update({"then_value": payload.value}, synchronize_session=False)
        # then_values_json aktualisieren (combine rules)
        rules_with_json = db.query(models.Rule).filter(
            models.Rule.then_category_id == cid,
            models.Rule.then_values_json.isnot(None)
        ).all()
        for r in rules_with_json:
            try:
                vals = json.loads(r.then_values_json or "[]")
                if old_value in vals:
                    vals = [payload.value if v == old_value else v for v in vals]
                    r.then_values_json = json.dumps(vals)
            except (ValueError, TypeError):
                # Ungueltige Werteliste in einer Kombinieren-Regel: Regel unveraendert lassen
                log.warning("combine_rule_values_unreadable", rule_id=r.id)
    db.commit()
    db.refresh(val)
    return val


# REQ-3007: Wert-Eigenschaften aktualisieren
@router.patch("/values/{vid}/properties", response_model=schemas.ValueRead, dependencies=[Depends(require_writer)])
def update_value_properties(vid: int, payload: schemas.ValuePropertiesUpdate, db: Session = Depends(get_db), current_user=Depends(require_writer)):
    """REQ-3007: Risiko, Datentyp und Fehlerwert eines Werts aktualisieren."""
    val = db.get(models.Value, vid)
    if not val:
        raise HTTPException(status_code=404, detail="Wert nicht gefunden")
    if payload.risk_weight is not None:
        val.risk_weight = payload.risk_weight
    if payload.vtype is not None:
        val.vtype = payload.vtype
    if payload.allowed is not None:
        val.allowed = payload.allowed
    _stamp_audit(val, current_user)
    db.commit()
    db.refresh(val)
    return val


# REQ-3008: Default-Wert setzen
@router.patch("/values/{vid}/set-default", response_model=schemas.ValueRead, dependencies=[Depends(require_writer)])
def set_default_value(vid: int, db: Session = Depends(get_db)):
    """REQ-3008: Setzt einen Wert als Default für seine Kategorie (nur einer pro Kategorie)."""
    val = db.get(models.Value, vid)
    if not val:
        raise HTTPException(status_code=404, detail="Wert nicht gefunden")
    # Vorherigen Default in dieser Kategorie zurücksetzen
    db.query(models.Value).filter(
        models.Value.category_id == val.category_id,
        models.Value.is_default.is_(True)
    ).update({"is_default": False})
    val.is_default = True
    db.commit()
    db.refresh(val)
    return val


# REQ-3008: Default-Wert entfernen
@router.patch("/values/{vid}/unset-default", response_model=schemas.ValueRead, dependencies=[Depends(require_writer)])
def unset_default_value(vid: int, db: Session = Depends(get_db)):
    """REQ-3008: Entfernt die Default-Markierung von einem Wert."""
    val = db.get(models.Value, vid)
    if not val:
        raise HTTPException(status_code=404, detail="Wert nicht gefunden")
    val.is_default = False
    db.commit()
    db.refresh(val)
    return val


# ---------------------------------------------------------------------------
# Regeln (REST)
# ---------------------------------------------------------------------------

@router.get("/projects/{pid}/rules", response_model=list)
def api_list_rules(pid: DbId, db: Session = Depends(get_db)):
    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    rules = db.query(models.Rule).filter(models.Rule.project_id == pid).order_by(models.Rule.id).all()
    return [
        {
            "id": r.id,
            "type": r.type,
            "name": r.name,
            "if_category_id": r.if_category_id,
            "if_value": r.if_value,
            "then_category_id": r.then_category_id,
            "then_value": r.then_value,
            "then_values_json": r.then_values_json,
        }
        for r in rules
    ]


def _detect_conflicts(new_rule: models.Rule, existing: list) -> list[int]:
    """REQ-3004: Prüft ob neue Regel Widersprüche mit bestehenden Regeln hat."""
    conflicts = []
    for r in existing:
        if r.id == new_rule.id:
            continue
        same_trigger = (r.if_category_id == new_rule.if_category_id
                        and r.if_value == new_rule.if_value
                        and r.then_category_id == new_rule.then_category_id)
        if not same_trigger:
            continue
        # exclude vs dependency/combine (gleicher Trigger, gleicher Zielwert)
        if new_rule.type in ("dependency",) and r.type == "exclude":
            if r.then_value == new_rule.then_value:
                conflicts.append(r.id)
        elif new_rule.type == "exclude" and r.type in ("dependency",):
            if r.then_value == new_rule.then_value:
                conflicts.append(r.id)
        # dependency vs dependency (gleicher Trigger, anderer Zielwert)
        elif new_rule.type == "dependency" and r.type == "dependency":
            if r.then_value != new_rule.then_value:
                conflicts.append(r.id)
        # combine vs dependency (Zielwert nicht in allowed_values)
        elif new_rule.type == "dependency" and r.type == "combine":
            import json as _json
            allowed = _json.loads(r.then_values_json or "[]")
            if new_rule.then_value not in allowed:
                conflicts.append(r.id)
        elif new_rule.type == "combine" and r.type == "dependency":
            import json as _json
            allowed = _json.loads(new_rule.then_values_json or "[]")
            if r.then_value not in allowed:
                conflicts.append(r.id)
    return conflicts


def _validated_rule(db: Session, pid: int, payload: schemas.RuleCreate, rule_id: Optional[int] = None) -> list:
    """REQ-3003 / B-19: Regel pruefen (Kategorien, Werte, Duplikat). Liefert die Zielwerte bei Combine."""
    cat_ids = {c.id: c for c in db.query(models.Category).filter(models.Category.project_id == pid).all()}

    # IF- und THEN-Kategorie müssen zum Projekt gehören
    if payload.if_category_id not in cat_ids or payload.then_category_id not in cat_ids:
        raise HTTPException(status_code=400, detail="Kategorie gehört nicht zu diesem Projekt.")

    # B-19: IF- und THEN-Kategorie dürfen nicht identisch sein
    if payload.if_category_id == payload.then_category_id:
        raise HTTPException(status_code=400, detail="IF- und THEN-Kategorie dürfen nicht identisch sein.")

    if_cat = cat_ids[payload.if_category_id]
    then_cat = cat_ids[payload.then_category_id]

    # B-19: Wert-Existenz prüfen
    if_values = [v.value for v in if_cat.values]
    then_values = [v.value for v in then_cat.values]

    if payload.if_value not in if_values:
        raise HTTPException(status_code=400, detail=f"Wert '{payload.if_value}' existiert nicht in Kategorie '{if_cat.name}'.")

    vals: list = []
    if payload.type in ("exclude", "dependency"):
        if not payload.then_value or not payload.then_value.strip():
            raise HTTPException(status_code=400, detail="Exclude-/Dependency-Regel benötigt einen Zielwert (then_value).")
        if payload.then_value not in then_values:
            raise HTTPException(status_code=400, detail=f"Wert '{payload.then_value}' existiert nicht in Kategorie '{then_cat.name}'.")

    if payload.type == "combine":
        vals = [v.strip() for v in (payload.then_values or []) if v and v.strip()]
        if not vals:
            raise HTTPException(status_code=400, detail="Combine-Regel benötigt mindestens einen Zielwert.")
        for v in vals:
            if v not in then_values:
                raise HTTPException(status_code=400, detail=f"Wert '{v}' existiert nicht in Kategorie '{then_cat.name}'.")

    # B-19: Duplikat-Prüfung (die bearbeitete Regel selbst zaehlt nicht)
    import json as _json
    for r in db.query(models.Rule).filter(models.Rule.project_id == pid).all():
        if r.id == rule_id or r.type != payload.type:
            continue
        if r.if_category_id != payload.if_category_id or r.then_category_id != payload.then_category_id:
            continue
        if r.if_value != payload.if_value:
            continue
        same = (sorted(_json.loads(r.then_values_json or "[]")) == sorted(vals) if payload.type == "combine"
                else r.then_value == (payload.then_value or ""))
        if same:
            raise HTTPException(status_code=409, detail="Diese Regel existiert bereits.")
    return vals


def _rule_read(db: Session, rule: models.Rule) -> schemas.RuleRead:
    """Antwort nach dem Speichern: Widersprueche und Pruefung auf tote Werte."""
    from .api_constraints import feasibility_report
    existing = db.query(models.Rule).filter(models.Rule.project_id == rule.project_id).all()
    report = feasibility_report(db, rule.project_id) or {}
    return schemas.RuleRead(
        id=rule.id,
        type=rule.type,
        name=rule.name,
        if_category_id=rule.if_category_id,
        if_value=rule.if_value,
        then_category_id=rule.then_category_id,
        then_value=rule.then_value,
        then_values_json=rule.then_values_json,
        conflict_with=_detect_conflicts(rule, existing),
        unreachable_values=[{"category": c, "value": v} for c, v in report.get("unreachable", [])],
        unsatisfiable=bool(report.get("unsatisfiable")),
        check_incomplete=bool(report.get("incomplete")),
    )


def _apply_rule(rule: models.Rule, payload: schemas.RuleCreate, vals: list) -> None:
    import json as _json
    rule.type = payload.type
    rule.name = (payload.name or "").strip() or None
    rule.if_category_id = payload.if_category_id
    rule.if_value = payload.if_value
    rule.then_category_id = payload.then_category_id
    rule.then_value = (payload.then_value or "") if payload.type != "combine" else ""
    rule.then_values_json = _json.dumps(vals) if payload.type == "combine" else None


@router.post("/projects/{pid}/rules", status_code=201, response_model=schemas.RuleRead, dependencies=[Depends(require_writer)])
def api_create_rule(pid: DbId, payload: schemas.RuleCreate, db: Session = Depends(get_db)):
    """REQ-3003: Neue Regel anlegen. REQ-3004: Konflikt-Erkennung. B-19: Validierung.

    Die Antwort nennt Widersprueche (conflict_with) und Werte, die durch die Regeln in keinem
    Testfall mehr vorkommen koennen (unreachable_values).
    """
    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden.")
    vals = _validated_rule(db, pid, payload)
    rule = models.Rule(project_id=pid)
    _apply_rule(rule, payload, vals)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return _rule_read(db, rule)


@router.put("/projects/{pid}/rules/{rid}", response_model=schemas.RuleRead, dependencies=[Depends(require_writer)])
def api_update_rule(pid: DbId, rid: DbId, payload: schemas.RuleCreate, db: Session = Depends(get_db),
                    current_user=Depends(require_writer)):
    """Klassische Regel bearbeiten: Art, Name, Wenn und Dann; gleiche Pruefungen wie beim Anlegen."""
    rule = db.get(models.Rule, rid)
    if not rule or rule.project_id != pid:
        raise HTTPException(status_code=404, detail="Regel nicht gefunden")
    vals = _validated_rule(db, pid, payload, rule_id=rid)
    _apply_rule(rule, payload, vals)
    _stamp_audit(rule, current_user)
    db.commit()
    db.refresh(rule)
    return _rule_read(db, rule)


@router.delete("/projects/{pid}/rules/{rid}", dependencies=[Depends(require_writer)])
def api_delete_rule(pid: DbId, rid: DbId, db: Session = Depends(get_db)):
    """REQ-3003: Regel löschen."""
    rule = db.get(models.Rule, rid)
    if not rule or rule.project_id != pid:
        raise HTTPException(status_code=404, detail="Regel nicht gefunden")
    db.delete(rule)
    db.commit()
    return {"ok": True, "id": rid}


@router.get("/projects/{pid}/generations", response_model=List[schemas.GenerationSummary])
def list_generations(pid: DbId, db: Session = Depends(get_db)):
    """REQ-2001: Generierungshistorie eines Projekts (neueste zuerst).

    REQ-6008: Enthaelt coverage_2wise_pct aus der gespeicherten Abdeckung (BUG K-08).
    BUG R-03: Antwort ist wieder eine Liste (wie dokumentiert und von
    bestehenden API-Nutzern erwartet), nicht {"generations": [...]}.
    """
    from .api_coverage import project_fingerprint, read_cached_coverage
    from ..schemas import GenerationSummary

    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    gens = (
        db.query(models.Generation)
        .filter(models.Generation.project_id == pid)
        .order_by(models.Generation.id.desc())
        .all()
    )
    fingerprint = project_fingerprint(db, pid)  # BUG K-08
    model_hash = generation_snapshot.fingerprint(generation_snapshot.build(db, pid))
    from ..stable_regeneration import delta as stored_delta
    names_by_id = {g.id: _generation_display_name(g) for g in gens}
    creator_ids = {g.created_by for g in gens if g.created_by}
    user_names = dict(
        db.query(User.id, User.username).filter(User.id.in_(creator_ids)).all()
    ) if creator_ids else {}
    # Anzahl Testfaelle je Generierung in einer Abfrage
    tc_counts = dict(
        db.query(models.TestCase.generation_id, func.count(models.TestCase.id))
        .filter(models.TestCase.generation_id.in_([g.id for g in gens]))
        .group_by(models.TestCase.generation_id)
        .all()
    ) if gens else {}
    result = []
    for g in gens:
        tc_count = tc_counts.get(g.id, 0)
        # REQ-6008: 2-wise Coverage % aus der gespeicherten Abdeckung (nur wenn aktuell)
        coverage_pct: Optional[float] = None
        cached = read_cached_coverage(g, fingerprint)
        if cached:
            coverage_pct = (cached.get("coverage_2wise") or {}).get("percentage")

        result.append(GenerationSummary(
            id=g.id,
            strategy=g.strategy,
            name=_generation_display_name(g),
            created_at=g.created_at.isoformat(),
            testcase_count=tc_count,
            coverage_2wise_pct=coverage_pct,
            params=_generation_params(g),
            created_by_name=user_names.get(g.created_by),
            model_changed=generation_snapshot.changed(g, model_hash),
            base_generation_id=g.base_generation_id,
            base_generation_name=names_by_id.get(g.base_generation_id),
            delta_counts=(stored_delta(g) or {}).get("counts"),
        ))
    return result


@router.get("/generations/{gid}/model-diff")
def generation_model_diff(gid: DbId, db: Session = Depends(get_db)) -> dict:
    """Was sich am Testmodell seit der Generierung geaendert hat (Kategorien, Werte, Regeln,
    Constraints, Orakel-Regeln). ``available`` ist False bei aelteren Generierungen ohne Modellstand."""
    g = db.get(models.Generation, gid)
    if not g:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    old = generation_snapshot.stored(g)
    if old is None:
        return {"generation_id": g.id, "available": False, "changed": None, "changes": None}
    current = generation_snapshot.build(db, g.project_id)
    changed = generation_snapshot.fingerprint(current) != (g.model_hash or generation_snapshot.fingerprint(old))
    return {"generation_id": g.id, "available": True, "changed": changed,
            "changes": generation_snapshot.diff(old, current) if changed else None}


@router.post("/projects/bulk-delete", response_model=schemas.BulkDeleteResponse, dependencies=[Depends(require_writer)])
def bulk_delete_projects(payload: schemas.BulkDeleteRequest, db: Session = Depends(get_db),
                         current_user=Depends(require_writer)):
    """REQ-2002: Mehrere Projekte loeschen (blockiert wenn Generierungen vorhanden)."""
    from ..services import delete_project as svc_delete_project
    deleted = 0
    blocked = []
    for pid in payload.project_ids:
        p = db.get(models.Project, pid)
        if not p or not can_write(db, pid, current_user):
            continue
        if hide_example_for(db, pid, current_user):
            deleted += 1
            continue
        try:
            svc_delete_project(db, pid, force=False)
            deleted += 1
        except HTTPException as e:
            if e.status_code == 409:
                blocked.append(pid)
            else:
                raise
    db.commit()
    return schemas.BulkDeleteResponse(deleted=deleted, blocked=blocked)


@router.post("/projects/bulk-delete-force", response_model=schemas.BulkDeleteResponse, dependencies=[Depends(require_writer)])
def bulk_delete_projects_force(payload: schemas.BulkDeleteRequest, db: Session = Depends(get_db),
                               current_user=Depends(require_writer)):
    """REQ-2002: Mehrere Projekte inkl. aller abhängiger Daten löschen."""
    from ..services import force_delete_project
    deleted = 0
    for pid in payload.project_ids:
        p = db.get(models.Project, pid)
        if not p or not can_write(db, pid, current_user):
            continue
        if hide_example_for(db, pid, current_user):
            deleted += 1
            continue
        force_delete_project(db, pid)
        deleted += 1
    db.commit()
    return schemas.BulkDeleteResponse(deleted=deleted, blocked=[])


# REQ-2004: Editierbarer Generierungsname
@router.patch("/generations/{gid}/rename", response_model=schemas.GenerationSummary, dependencies=[Depends(require_writer)])
def rename_generation(gid: int, payload: schemas.GenerationRenameRequest, db: Session = Depends(get_db)):
    """REQ-2004: Setzt einen benutzerdefinierten Namen fuer eine Generierung."""
    g = db.get(models.Generation, gid)
    if not g:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    g.name = payload.name
    db.commit()
    db.refresh(g)
    tc_count = db.query(models.TestCase).filter(models.TestCase.generation_id == g.id).count()
    return schemas.GenerationSummary(
        id=g.id,
        strategy=g.strategy,
        name=g.name,
        created_at=g.created_at.isoformat(),
        testcase_count=tc_count,
    )


# REQ-3009: Einzelne Generierung löschen
@router.delete("/generations/{gid}", dependencies=[Depends(require_writer)])
def delete_generation(gid: int, undo: bool = False, db: Session = Depends(get_db)):
    """REQ-3009: Löscht eine Generierung inkl. aller Testfälle.
    Mit ``undo=true`` enthaelt die Antwort einen signierten Schnappschuss fuer Rueckgaengig."""
    g = db.get(models.Generation, gid)
    if not g:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden.")
    restore_data = generation_restore.snapshot(db, g, _generation_display_name(g)) if undo else None
    db.delete(g)
    db.commit()
    result: dict = {"ok": True, "id": gid}
    if restore_data is not None:
        result["restore"] = restore_data
    return result


@router.post("/projects/{pid}/generations/restore", status_code=201, dependencies=[Depends(require_writer)])
def restore_generation(pid: DbId, payload: schemas.GenerationRestoreRequest, db: Session = Depends(get_db)) -> dict:
    """Rueckgaengig: legt eine geloeschte Generierung aus ihrem Schnappschuss wieder an."""
    if not db.get(models.Project, pid):
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    try:
        gen = generation_restore.restore(db, pid, payload.model_dump())
    except (generation_restore.RestoreError, ValueError, TypeError):
        db.rollback()
        raise HTTPException(status_code=400, detail="Die Generierung kann nicht wiederhergestellt werden.") from None
    from .api_coverage import store_generation_coverage
    store_generation_coverage(db, gen)
    db.commit()
    return {"id": gen.id, "name": gen.name}


# ---------------------------------------------------------------------------
# Grenzwertanalyse (BVA) - REQ-0306
# ---------------------------------------------------------------------------

class BvaRequest(BaseModel):
    min_val: float
    max_val: float
    points: int = 2
    allowed: bool = True


class BvaResponse(BaseModel):
    values: list[str]
    category_id: int
    # Minimum und Maximum waren vertauscht und wurden getauscht (REQ-0306); Hinweis fuer die Oberflaeche
    swapped: bool = False
    warnings: list[str] = []


@router.post("/categories/{cid}/bva", response_model=BvaResponse, dependencies=[Depends(require_writer)])
def generate_bva_for_category(cid: DbId, payload: BvaRequest, db: Session = Depends(get_db)):
    """REQ-0306: Grenzwertanalyse."""
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    try:
        bva_values = generate_bva_values(min_val=payload.min_val, max_val=payload.max_val, points=payload.points)
    except BVAError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    for val_str in bva_values:
        v = models.Value(category_id=cid, value=val_str, risk_weight=1, allowed=payload.allowed)
        db.add(v)
    db.commit()
    swapped = payload.min_val > payload.max_val
    warnings = ([f"Minimum ({payload.min_val:g}) und Maximum ({payload.max_val:g}) waren vertauscht "
                 "und wurden getauscht."] if swapped else [])
    return BvaResponse(values=bva_values, category_id=cid, swapped=swapped, warnings=warnings)


class BvaMultiRangeResponse(BaseModel):
    values: list[str]
    category_id: int


@router.post("/categories/{cid}/bva/ranges", response_model=BvaMultiRangeResponse, dependencies=[Depends(require_writer)])
def generate_multi_range_bva_for_category(
    cid: DbId,
    payload: schemas.BVAMultiRangeRequest,
    db: Session = Depends(get_db),
):
    """REQ-3064: Mehrere BVA-Bereiche direkt erfassen und als Werte übernehmen."""
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")
    try:
        from ..services import apply_multi_range_bva_to_parameter

        results = apply_multi_range_bva_to_parameter(
            [
                {"min_val": r.min_val, "max_val": r.max_val, "allowed": r.allowed}
                for r in payload.ranges
            ],
            payload.points,
        )
    except BVAError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    values = []
    for item in results:
        value = item["name"]
        values.append(value)
        db.add(models.Value(category_id=cid, value=value, risk_weight=1, allowed=item["allowed"]))

    db.commit()
    return BvaMultiRangeResponse(values=values, category_id=cid)


# ---------------------------------------------------------------------------
# REQ-6007: Extended BVA for date, time, datetime, string length
# ---------------------------------------------------------------------------

@router.post("/categories/{cid}/bva/extended", response_model=schemas.BVAExtendedResponse, dependencies=[Depends(require_writer)])
def generate_extended_bva_for_category(
    cid: DbId,
    payload: schemas.BVAExtendedRequest,
    db: Session = Depends(get_db),
):
    """REQ-6007: Erweiterte BVA mit Datentypen (Datum, Uhrzeit, Stringlaenge).

    Unterstuetzt type: 'number', 'date', 'time', 'datetime', 'strlen'.
    Typspezifische Optionen ueber 'options'-Feld.
    """
    cat = db.get(models.Category, cid)
    if not cat:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")

    bva_type = payload.type
    points = payload.points
    options = payload.options or {}
    results_list = []

    # Restbefund C-14: Unbekannte oder zum Typ unpassende Optionen nicht still ignorieren
    allowed_options = {
        "number": set(),
        "date": {"format", "extras"},
        "time": {"format", "step", "extras"},
        "datetime": {"step", "extras", "timezone"},
        "strlen": {"charset", "extras"},
    }[bva_type]
    unknown = sorted(set(options) - allowed_options)
    if unknown:
        raise HTTPException(status_code=400, detail={
            "code": "bva_unknown_option",
            "detail": f"Unbekannte Option(en) fuer Typ {bva_type}: {', '.join(unknown)}"})

    try:
        if bva_type == "number":
            # Bestehende Logik fuer Zahlen
            from ..services import apply_multi_range_bva_to_parameter
            results = apply_multi_range_bva_to_parameter(
                [{"min_val": r.min_val, "max_val": r.max_val, "allowed": r.allowed}
                 for r in payload.ranges],
                points,
            )
            for item in results:
                results_list.append(schemas.BVAExtendedResult(
                    value=item["name"],
                    is_error=item["is_error"],
                    vtype="number",
                    label="",
                ))

        else:
            # BUG C-05: alle Bereiche gemeinsam berechnen (gueltig/ungueltig, Ueberschneidung,
            # Min > Max) statt jeden Bereich isoliert
            from combinatorics.boundary_value import TypedRange, generate_multi_range_bva_typed
            bva_vals = generate_multi_range_bva_typed(
                bva_type,
                [TypedRange(r.min_val, r.max_val, r.allowed) for r in payload.ranges],
                points,
                options,
            )
            for bv in bva_vals:
                results_list.append(schemas.BVAExtendedResult(
                    value=bv.value,
                    is_error=bv.is_error,
                    vtype=bv.vtype,
                    label=bv.label,
                ))

    except BVAError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    # Werte in DB speichern
    for item in results_list:
        db.add(models.Value(
            category_id=cid,
            value=item.value,
            risk_weight=1,
            allowed=not item.is_error,
            # BUG C-06: Typ uebernehmen, soweit das Wertmodell ihn kennt
            # (number/date/time); strlen und datetime bleiben "string".
            vtype=item.vtype if item.vtype in schemas.VALID_VTYPES else "string",
        ))
    db.commit()

    return schemas.BVAExtendedResponse(values=results_list, category_id=cid)


# ---------------------------------------------------------------------------
# REQ-4021/REQ-4024: Projekt aktualisieren mit Optimistic Concurrency + Audit
# ---------------------------------------------------------------------------

class ProjectUpdate(BaseModel):
    name: Optional[str] = PydanticField(default=None, min_length=1, max_length=200)
    version: Optional[int] = None

    @field_validator("name")
    @classmethod
    def _no_control_chars(cls, v: Optional[str]) -> Optional[str]:
        return reject_control_chars(v)  # BUG A-02


@router.put("/projects/{pid}", response_model=schemas.ProjectRead)
def update_project(
    pid: DbId,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_writer),
):
    """REQ-4021: Projekt aktualisieren; Version-Konflikt -> 409."""
    from ..concurrency import update_with_version
    update_data = payload.model_dump(exclude={"version"}, exclude_unset=True)
    if "name" in update_data:
        ensure_example_admin(db, pid, current_user)
    if update_data.get("name") and find_project_by_name(db, update_data["name"], exclude_id=pid):
        raise HTTPException(status_code=409,
                            detail=f"Ein Projekt mit dem Namen '{update_data['name']}' existiert bereits.")
    return update_with_version(
        db=db,
        model=models.Project,
        entity_id=pid,
        client_version=payload.version,
        update_data=update_data,
        current_user_id=current_user.id,
    )
