"""Statischer Test (Reviews): eigener Bereich, unabhaengig von der Anforderungs-Analyse."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

from ..database import Base


class ReviewListEntry(Base):
    """Eintrag einer Review-Liste, je Sprache (de/en) getrennt.

    kind: ``badword`` (missverstaendliches Wort oder Wendung; ``*`` am Ende = beliebige Endung)
    oder ``check`` (Punkt der Checkliste typischer Schwachstellen in Anforderungen).
    origin: ``default`` (mitgeliefert), ``user`` (von Hand) oder ``ai`` (Vorschlag eines Review-Agenten).
    """
    __tablename__ = "review_list_entries"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String(10), nullable=False, index=True)
    language = Column(String(2), nullable=False, default="de", index=True)
    term = Column(String(300), nullable=False)
    hint = Column(Text, nullable=False, default="")
    active = Column(Boolean, nullable=False, default=True)
    origin = Column(String(10), nullable=False, default="user")
    position = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=True)
    updated_by_name = Column(String(150), nullable=True)
