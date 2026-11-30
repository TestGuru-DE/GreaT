"""Einsteiger-Tour: Fortschritt je Benutzer (Lernpunkte).

Der Fortschritt liegt als JSON in users.tour_state:
    {"seen": bool, "dismissed": bool, "completed": ["lektion_a", ...]}
- seen: Willkommensdialog wurde angezeigt (erscheint sonst beim naechsten Anmelden)
- dismissed: Tour wurde ausgeblendet ("Nicht mehr anzeigen")
- completed: erledigte Lektionen; die Punkte vergibt der Lektionskatalog im Frontend

"Datenbank zuruecksetzen" leert den Fortschritt aller Benutzer, damit die Tour wieder erscheint.
"""
from __future__ import annotations

import json
import re
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from ..auth_deps import get_current_user
from ..database import get_db
from ..models.auth import User

router = APIRouter(prefix="/auth/me/tour", tags=["Einsteiger-Tour"])

LESSON_ID = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
MAX_LESSONS = 100


class TourState(BaseModel):
    seen: bool = False
    dismissed: bool = False
    completed: List[str] = Field(default_factory=list)


class TourUpdate(BaseModel):
    seen: Optional[bool] = None
    dismissed: Optional[bool] = None


class LessonDone(BaseModel):
    lesson: str = Field(min_length=1, max_length=40)

    @field_validator("lesson")
    @classmethod
    def check_id(cls, v: str) -> str:
        if not LESSON_ID.match(v):
            raise ValueError("Ungueltige Lektion")
        return v


def load_state(user: User) -> TourState:
    try:
        return TourState.model_validate(json.loads(user.tour_state)) if user.tour_state else TourState()
    except (ValueError, TypeError):
        return TourState()


def _save(db: Session, user: User, state: TourState) -> TourState:
    user.tour_state = json.dumps(state.model_dump(), ensure_ascii=False)
    db.commit()
    return state


@router.get("", response_model=TourState)
def get_tour(current_user: User = Depends(get_current_user)):
    return load_state(current_user)


@router.put("", response_model=TourState)
def update_tour(payload: TourUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    state = load_state(current_user)
    if payload.seen is not None:
        state.seen = payload.seen
    if payload.dismissed is not None:
        state.dismissed = payload.dismissed
    return _save(db, current_user, state)


@router.post("/complete", response_model=TourState)
def complete_lesson(payload: LessonDone, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    state = load_state(current_user)
    if payload.lesson not in state.completed and len(state.completed) < MAX_LESSONS:
        state.completed.append(payload.lesson)
        return _save(db, current_user, state)
    return state


@router.post("/reset", response_model=TourState)
def reset_tour(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Fortschritt loeschen und die Tour wieder anbieten (Einstellungen: "Tour neu starten")."""
    return _save(db, current_user, TourState())
