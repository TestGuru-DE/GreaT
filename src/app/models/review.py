"""Statischer Test (Reviews): eigener Bereich, unabhaengig von der Anforderungs-Analyse."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text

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


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Review(Base):
    """Ein Review: Sammlung von Anforderungen, die gemeinsam geprueft werden (statischer Test)."""
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    language = Column(String(2), nullable=False, default="de")      # Sprache der Anforderungen (de/en)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_name = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=_now, nullable=False)
    updated_at = Column(DateTime, default=_now, onupdate=_now, nullable=False)


class ReviewItem(Base):
    """Eine zu pruefende Anforderung eines Reviews.

    item_type: ``requirement`` (Bewertung nach ISO 29148) oder ``user_story`` (zusaetzlich INVEST).
    type_auto: Typ wurde automatisch erkannt; nach einer Aenderung von Hand False.
    """
    __tablename__ = "review_items"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False, default=0)
    key = Column(String(100), nullable=True)                         # externe Kennung, z. B. "SHOP-12"
    title = Column(String(300), nullable=False, default="")
    text = Column(Text, nullable=False, default="")
    item_type = Column(String(20), nullable=False, default="requirement")
    type_auto = Column(Boolean, nullable=False, default=True)
    source_name = Column(String(255), nullable=True)                 # Dateiname oder "Text"
    source_kind = Column(String(20), nullable=False, default="text")
    source_ref = Column(String(200), nullable=True)                  # z. B. "Seite 2"
    created_at = Column(DateTime, default=_now, nullable=False)


class ReviewRun(Base):
    """KI-Review einer Anforderung (Kette ``review``) mit Dialog, Bewertung je Kriterium und Befunden.

    Text, Titel und Typ der Anforderung werden als Momentaufnahme gespeichert, damit Zitate und
    Bewertung auch nach spaeteren Aenderungen nachvollziehbar bleiben. Mehrere Anforderungen
    werden nacheinander geprueft (Status ``queued`` bis zum Start).
    """
    __tablename__ = "review_runs"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("review_items.id", ondelete="SET NULL"), nullable=True, index=True)
    item_title = Column(String(300), nullable=False, default="")
    item_type = Column(String(20), nullable=False, default="requirement")
    input_text = Column(Text, nullable=False, default="")
    provider_id = Column(Integer, ForeignKey("ai_providers.id", ondelete="SET NULL"), nullable=True)
    provider_name = Column(String(100), nullable=False, default="")
    model = Column(String(200), nullable=False, default="")
    language = Column(String(2), nullable=False, default="de")
    status = Column(String(20), nullable=False, default="queued")    # queued, running, done, failed
    error_code = Column(String(50), nullable=True)
    failed_step = Column(Integer, nullable=True)
    step_count = Column(Integer, nullable=False, default=0)
    chain_version = Column(String(40), nullable=True)
    steps_json = Column(Text, nullable=False, default="[]")
    ratings_json = Column(Text, nullable=False, default="{}")       # Kriterium -> 1..5
    summary = Column(Text, nullable=True)
    list_suggestions_json = Column(Text, nullable=False, default="[]")   # neue Listeneintraege (Vorschlag)
    total_tokens = Column(Integer, nullable=False, default=0)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_name = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=_now, nullable=False)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    step_started_at = Column(DateTime, nullable=True)


class ReviewFinding(Base):
    """Befund eines KI-Reviews: Kriterium, Schweregrad, Zitat, Problem und Verbesserungsvorschlag.

    Pruefung wie bei den Analyse-Vorschlaegen: annehmen oder ablehnen (mit optionalem Grund).
    Angenommene Befunde gehen in den Bericht; der Anforderungstext bleibt unveraendert.
    """
    __tablename__ = "review_findings"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("review_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False, default=0)
    criterion = Column(String(30), nullable=False, default="other")
    severity = Column(String(10), nullable=False, default="medium")  # critical, high, medium, low
    issue = Column(Text, nullable=False, default="")
    suggestion = Column(Text, nullable=True)
    source_quote = Column(Text, nullable=True)
    quote_start = Column(Integer, nullable=True)
    quote_end = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False, default="open")      # open, accepted, rejected
    reviewed_by_name = Column(String(50), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    reject_reason = Column(String(20), nullable=True)                # wrong, duplicate, irrelevant, no_source
    reject_note = Column(String(500), nullable=True)
    updated_at = Column(DateTime, default=_now, onupdate=_now, nullable=False)
