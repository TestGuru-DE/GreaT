"""Anforderungen eines Reviews: Typ erkennen (Anforderung oder User Story) und Importbaum flach machen."""
from __future__ import annotations

import re
from typing import Iterator, List, Tuple

from ..ai import importer

ITEM_TYPES = ("requirement", "user_story")

# "Als <Rolle> moechte/will ich ..." bzw. "As a <role>, I want ..." am Anfang des Texts
_STORY = re.compile(
    r"^\W*(?:\*\*)?\s*(?:als\b[^.\n]{1,200}?\b(?:m(?:ö|oe)chte|will|wünsche|wuensche)\s+ich\b"
    r"|as\s+(?:an?|the)\b[^.\n]{1,200}?\bi\s+(?:want|would\s+like|need|wish)\b)",
    re.IGNORECASE)


def detect_type(text: str, title: str = "") -> str:
    """User Story, wenn Titel oder Textanfang dem Muster "Als … moechte ich …" folgt, sonst Anforderung."""
    for part in (text or "", title or ""):
        head = " ".join(part.strip().split())[:400]
        if head and _STORY.search(head):
            return "user_story"
        # Erste nichtleere Zeile nach einer Ueberschrift (z. B. "**User Story X**\nAls ...")
        lines = [ln.strip() for ln in part.splitlines() if ln.strip()]
        if len(lines) > 1 and _STORY.search(" ".join(" ".join(lines[1:3]).split())[:400]):
            return "user_story"
    return "requirement"


def flatten(items: List[importer.Item], prefix: str = "") -> Iterator[Tuple[importer.Item, str]]:
    """Importbaum flach durchlaufen; liefert jedes Element mit Text und seinem Pfad-Titel.

    Ueberschriften ohne eigenen Text dienen nur als Pfad ("Kapitel › Abschnitt").
    """
    for it in items:
        title = (it.title or "").strip()
        path = f"{prefix} › {title}" if prefix and title else (title or prefix)
        if (it.text or "").strip():
            yield it, path
        yield from flatten(it.children, path)
