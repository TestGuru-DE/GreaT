"""REQ-4025: Benutzerverwaltung API-Endpunkte.

Admin kann Nutzer verwalten (CRUD), Passwort aendern.
Alle Endpunkte erfordern Admin-Rolle (außer Passwort-aendern fuer sich selbst).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, update
from sqlalchemy.orm import Session

from ..database import Base, get_db
from ..api_types import DbId
from ..models.auth import User
from ..auth_deps import get_current_user, require_admin, require_writer
from ..password_policy import PasswordError
from ..auth_service import admin_set_password, increment_token_version
from ..schemas import UserCreate, UserUpdate, UserPasswordChange, UserRead

# Admin-only router fuer CRUD-Operationen
router = APIRouter(
    prefix="/api/users",
    tags=["users"],
    dependencies=[Depends(require_admin)],
)


@router.get("/", response_model=list[UserRead])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """REQ-4025: Listet alle Nutzer (Admin nur)."""
    users = db.query(User).order_by(User.id).all()
    return users


@router.post("/", response_model=UserRead, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """REQ-4025: Erstellt einen neuen Nutzer (Admin nur)."""
    # B-22: Case-insensitive Duplikat-Prüfung
    existing = db.query(User).filter(
        func.lower(User.username) == payload.username.lower()
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Nutzername '{payload.username}' existiert bereits",
        )

    new_user = User(
        username=payload.username,
        role=payload.role,
        is_active=True,
        # B-22: Admin-created users must change password on first login.
        # BUG A-01: nicht fuer api_user (kann sich nicht anmelden, nur per Token).
        default_password_active=payload.role != "api_user",
    )
    new_user.set_password(payload.password)
    db.add(new_user)
    db.flush()
    # Beispielprojekte sind fuer jeden Nutzer sichtbar
    from ..project_access import share_examples_with
    share_examples_with(db, new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.put("/{user_id}", response_model=UserRead)
def update_user(
    user_id: DbId,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """REQ-4025: Aktualisiert Rolle und/oder is_active (Admin nur).

    Admin kann sich selbst nicht deaktivieren oder seine eigene Rolle aendern.
    """
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Nutzer nicht gefunden")

    # Admin kann sich selbst nicht deaktivieren
    if target.id == current_user.id and payload.is_active is False:
        raise HTTPException(
            status_code=403,
            detail="Du kannst dich selbst nicht deaktivieren",
        )

    # Admin kann seine eigene Rolle nicht aendern
    if target.id == current_user.id and payload.role is not None:
        raise HTTPException(
            status_code=403,
            detail="Du kannst deine eigene Rolle nicht aendern",
        )

    if payload.role is not None:
        target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active

    # B-06: Sitzungen invalidieren bei Rollenaeanderung oder Deaktivierung
    if payload.role is not None or payload.is_active is False:
        increment_token_version(db, target)

    db.commit()
    db.refresh(target)
    return target


def _release_user_references(db: Session, user_id: int) -> None:
    """Loest alle Verweise auf den Nutzer, damit er geloescht werden kann.

    Optionale Verweise (z. B. last_modified_by, created_by) werden geleert,
    die Datensaetze bleiben erhalten. Zeilen, die ohne den Nutzer keinen Sinn
    haben (Projektmitgliedschaften, Refresh- und API-Tokens, KI-Freigaben),
    werden entfernt. Nicht jede Spalte hat in jeder Datenbank ein passendes
    ON DELETE (aeltere Datenbanken, Spalten ohne Regel), daher explizit.
    """
    users_table = User.__table__
    for table in Base.metadata.sorted_tables:
        if table is users_table:
            continue
        for column in table.c:
            if not any(fk.column.table is users_table for fk in column.foreign_keys):
                continue
            where = column == user_id
            if column.nullable:
                db.execute(update(table).where(where).values({column.name: None}))
            else:
                db.execute(delete(table).where(where))


@router.delete("/{user_id}")
def delete_user(
    user_id: DbId,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """REQ-4025: Loescht einen Nutzer (Admin nur, nicht sich selbst).

    Verweise auf den Nutzer werden vorher geloest (siehe _release_user_references).
    """
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Nutzer nicht gefunden")

    # Kann sich selbst nicht loeschen
    if target.id == current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Du kannst dich selbst nicht loeschen",
        )

    _release_user_references(db, user_id)
    db.delete(target)
    db.commit()
    return {"message": f"Nutzer '{target.username}' geloescht"}


# ---------------------------------------------------------------------------
# Passwort-Aenderung: Jeder authentifizierte Nutzer kann sein eigenes Passwort
# aendern; Admin kann das Passwort jedes Nutzers aendern.
# Dieser Endpunkt hat KEINE Admin-Dependency auf Router-Ebene.
# ---------------------------------------------------------------------------

# B-07: Passwort-Reset nur fuer Admins
password_router = APIRouter(
    prefix="/api/users",
    tags=["users"],
    dependencies=[Depends(require_admin)],
)


@password_router.put("/{user_id}/password")
def change_password(
    user_id: DbId,
    payload: UserPasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """B-07: Aendert das Passwort eines Nutzers (Admin nur).

    B-06: Invalidiert alle Sitzungen des Ziel-Nutzers nach Passwortwechsel.
    """
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Nutzer nicht gefunden")

    try:
        admin_set_password(db, target, payload.new_password)
    except PasswordError as exc:
        raise HTTPException(status_code=400, detail=exc.code) from exc
    return {"message": f"Passwort fuer '{target.username}' geaendert"}