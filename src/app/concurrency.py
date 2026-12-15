"""Optimistic Concurrency Control.

REQ-4021: Versionsfeld + Konflikterkennung (HYBRID-Ansatz, ADR-012)
REQ-4024: Audit-Trail (last_modified_by, last_modified_at)
"""
from datetime import datetime, timezone
from typing import Iterable, Optional, Type, TypeVar
from fastapi import HTTPException
from sqlalchemy import inspect, update
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import set_committed_value

M = TypeVar("M")

# Spalten, die ein generisches Update nie setzt (Schluessel, Version, Herkunft, Rechte)
PROTECTED_FIELDS = frozenset({
    "id", "version", "created_at", "created_by", "updated_at", "last_modified_by",
    "last_modified_at", "owner_id", "user_id", "project_id", "is_system", "is_example",
    "archived_at",
})


def _conflict(client_version: Optional[int], server_version: Optional[int]) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={
            "type": "version_conflict",
            "message": "Diese Ressource wurde zwischenzeitlich geaendert",
            "client_version": client_version,
            "server_version": server_version,
        }
    )


def _claim_version(db: Session, model, entity, entity_id: int, current_version: int) -> None:
    """Version atomar per UPDATE ... WHERE version = gelesene Version erhoehen.

    Hat ein anderer Vorgang die Zeile seit dem Lesen geaendert, trifft das UPDATE
    keine Zeile: 409 statt eines verlorenen Updates.
    """
    mapper = inspect(model, raiseerr=False)
    if mapper is None:  # kein SQLAlchemy-Modell (z. B. Attrappen in Unit-Tests)
        entity.version = current_version + 1
        return
    stmt = (
        update(model)
        .where(model.id == entity_id, model.version == current_version)
        .values(version=current_version + 1)
        .execution_options(synchronize_session=False)
    )
    if db.execute(stmt).rowcount != 1:
        db.rollback()
        fresh = db.get(model, entity_id)
        raise _conflict(current_version, getattr(fresh, "version", None))
    # Wert ist bereits in der Datenbank: ohne erneutes UPDATE im Objekt vermerken
    set_committed_value(entity, "version", current_version + 1)


def _allowed_fields(model, entity, allowed_fields: Optional[Iterable[str]]) -> set:
    """Felder, die update_with_version setzen darf (nie geschuetzte Spalten)."""
    if allowed_fields is not None:
        names = set(allowed_fields)
    else:
        mapper = inspect(model, raiseerr=False)
        names = ({attr.key for attr in mapper.column_attrs} if mapper is not None
                 else set(vars(entity)))
    return names - PROTECTED_FIELDS


def check_version(
    db: Session,
    model: Type[M],
    entity_id: int,
    client_version: Optional[int],
) -> M:
    """Prueft die Version und inkrementiert sie bei Erfolg.

    Args:
        db: Datenbank-Session
        model: SQLAlchemy-Model-Klasse
        entity_id: ID der Entitaet
        client_version: Version vom Client (None bei erstem Zugriff)

    Returns:
        Die aktualisierte Entitaet mit inkrementierter Version

    Raises:
        HTTPException 404: Nicht gefunden
        HTTPException 409: Version-Konflikt
    """
    entity = db.get(model, entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Ressource nicht gefunden")

    current_version = getattr(entity, "version", None)

    # Wenn Client eine Version sendet, pruefe auf Konflikt
    if client_version is not None and current_version is not None:
        if current_version != client_version:
            raise _conflict(client_version, current_version)

    # Version atomar inkrementieren (WHERE version = gelesene Version)
    if current_version is not None:
        _claim_version(db, model, entity, entity_id, current_version)

    return entity


def update_with_version(
    db: Session,
    model: Type[M],
    entity_id: int,
    client_version: Optional[int],
    update_data: dict,
    current_user_id: Optional[int] = None,  # REQ-4024: Audit-Trail
    allowed_fields: Optional[Iterable[str]] = None,
) -> M:
    """Update mit Version-Pruefung, automatischem Inkrement und Audit-Trail.

    Args:
        db: Datenbank-Session
        model: SQLAlchemy-Model-Klasse
        entity_id: ID der Entitaet
        client_version: Version vom Client (None = kein Konflikt-Check)
        update_data: Dictionary mit Feldern zum Aktualisieren
        current_user_id: ID des aktuellen Users fuer Audit-Trail (REQ-4024)
        allowed_fields: Felder, die gesetzt werden duerfen; ohne Angabe alle Spalten
            ausser den geschuetzten (PROTECTED_FIELDS). Andere Schluessel werden ignoriert.

    Returns:
        Die aktualisierte Entitaet

    Raises:
        HTTPException 404: Nicht gefunden
        HTTPException 409: Version-Konflikt
    """
    entity = check_version(db, model, entity_id, client_version)

    # Nur erlaubte Felder uebernehmen (kein Mass-Assignment)
    allowed = _allowed_fields(model, entity, allowed_fields)
    for key, value in update_data.items():
        if key in allowed and hasattr(entity, key):
            setattr(entity, key, value)

    # REQ-4024: Audit-Trail setzen
    if current_user_id is not None:
        if hasattr(entity, "last_modified_by"):
            entity.last_modified_by = current_user_id
        if hasattr(entity, "last_modified_at"):
            entity.last_modified_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(entity)
    return entity