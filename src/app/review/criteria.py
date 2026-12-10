"""Pruefkriterien der KI-Review-Kette und Texte fuer die Platzhalter.

- ISO/IEC/IEEE 29148: Merkmale guter einzelner Anforderungen; gelten fuer jede Anforderung.
- INVEST: zusaetzlich fuer User Stories.

Die KI bewertet jedes Kriterium mit 1 (nicht erfuellt) bis 5 (voll erfuellt) und nennt Befunde
mit Kriterium, Schweregrad, Zitat und Verbesserungsvorschlag.

Platzhalter der Kette ``review``:
- ``{kriterien}``  Kriterien mit Schluessel und Erklaerung (je nach Typ der Anforderung)
- ``{badwords}``   in der Anforderung gefundene Bad-Words und die aktive Bad-Word-Liste
- ``{checkliste}`` aktive Punkte der Checkliste typischer Schwachstellen
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from ..models.review import ReviewListEntry
from . import lists as review_lists

ISO = ("necessary", "appropriate", "unambiguous", "complete", "singular", "feasible",
       "verifiable", "correct", "conforming")
INVEST = ("independent", "negotiable", "valuable", "estimable", "small", "testable")
OTHER = "other"
SEVERITIES = ("critical", "high", "medium", "low")

LIST_MAX_CHARS = 6000

_TEXT: Dict[str, Dict[str, Tuple[str, str]]] = {
    "de": {
        "necessary": ("Notwendig", "beschreibt eine echte Fähigkeit oder Bedingung; ohne sie fehlt etwas"),
        "appropriate": ("Angemessen", "passende Detailtiefe, keine vorweggenommene Lösung"),
        "unambiguous": ("Eindeutig", "lässt nur eine Auslegung zu, keine vagen Wörter"),
        "complete": ("Vollständig", "nennt alles Nötige, auch Fehler-, Ausnahme- und Grenzfälle"),
        "singular": ("Einzeln", "genau eine Anforderung, nicht mehrere verknüpft"),
        "feasible": ("Machbar", "mit vertretbarem Aufwand umsetzbar"),
        "verifiable": ("Prüfbar", "objektiv nachweisbar, z. B. durch Test mit klarem Ergebnis"),
        "correct": ("Korrekt", "gibt den Bedarf richtig wieder, keine Widersprüche"),
        "conforming": ("Konform", "folgt Vorlage, Sprachregeln und Begriffen des Projekts"),
        "independent": ("Unabhängig", "möglichst ohne Abhängigkeit von anderen Stories umsetzbar"),
        "negotiable": ("Verhandelbar", "beschreibt das Ziel, nicht eine festgelegte Lösung"),
        "valuable": ("Wertvoll", "bringt Nutzern oder Kunden erkennbaren Nutzen"),
        "estimable": ("Schätzbar", "genug verstanden, um den Aufwand zu schätzen"),
        "small": ("Klein", "passt in eine Iteration"),
        "testable": ("Testbar", "hat Akzeptanzkriterien, die sich testen lassen"),
        "other": ("Sonstiges", "passt zu keinem Kriterium"),
    },
    "en": {
        "necessary": ("Necessary", "describes a real capability or condition; without it something is missing"),
        "appropriate": ("Appropriate", "suitable level of detail, no premature solution"),
        "unambiguous": ("Unambiguous", "allows only one interpretation, no vague words"),
        "complete": ("Complete", "states everything needed, including error, exception and edge cases"),
        "singular": ("Singular", "exactly one requirement, not several combined"),
        "feasible": ("Feasible", "can be implemented with reasonable effort"),
        "verifiable": ("Verifiable", "can be proven objectively, e.g. by a test with a clear result"),
        "correct": ("Correct", "reflects the need correctly, no contradictions"),
        "conforming": ("Conforming", "follows the project's template, language rules and terms"),
        "independent": ("Independent", "can be implemented without depending on other stories where possible"),
        "negotiable": ("Negotiable", "describes the goal, not a fixed solution"),
        "valuable": ("Valuable", "brings recognisable value to users or customers"),
        "estimable": ("Estimable", "understood well enough to estimate the effort"),
        "small": ("Small", "fits into one iteration"),
        "testable": ("Testable", "has acceptance criteria that can be tested"),
        "other": ("Other", "fits no criterion"),
    },
}

_HEAD = {
    "de": {"iso": "ISO/IEC/IEEE 29148 (jede Anforderung)", "invest": "INVEST (User Story)",
           "found": "In dieser Anforderung gefunden", "none_found": "In dieser Anforderung wurden keine Bad-Words gefunden.",
           "list": "Bad-Word-Liste (* = beliebige Endung)", "empty": "(keine Einträge)"},
    "en": {"iso": "ISO/IEC/IEEE 29148 (every requirement)", "invest": "INVEST (user story)",
           "found": "Found in this requirement", "none_found": "No bad words were found in this requirement.",
           "list": "Bad word list (* = any ending)", "empty": "(no entries)"},
}


def _lang(language: str) -> str:
    return language if language in _TEXT else "de"


def criteria_for(item_type: str) -> List[str]:
    return list(ISO) + (list(INVEST) if item_type == "user_story" else [])


def normalize_criterion(value: object) -> str:
    v = str(value or "").strip().lower()
    return v if v in ISO or v in INVEST else OTHER


def label(criterion: str, language: str = "de") -> str:
    return _TEXT[_lang(language)].get(criterion, _TEXT[_lang(language)][OTHER])[0]


def criteria_text(item_type: str, language: str = "de") -> str:
    lang = _lang(language)
    texts, head = _TEXT[lang], _HEAD[lang]
    out = [head["iso"] + ":"]
    out += [f"- {k} ({texts[k][0]}): {texts[k][1]}" for k in ISO]
    if item_type == "user_story":
        out += ["", head["invest"] + ":"]
        out += [f"- {k} ({texts[k][0]}): {texts[k][1]}" for k in INVEST]
    return "\n".join(out)


def _entries(db: Session, kind: str, language: str) -> List[ReviewListEntry]:
    return (db.query(ReviewListEntry)
            .filter(ReviewListEntry.kind == kind, ReviewListEntry.language == _lang(language),
                    ReviewListEntry.active.is_(True))
            .order_by(ReviewListEntry.position, ReviewListEntry.id).all())


def _cap(lines: List[str]) -> str:
    out, size = [], 0
    for line in lines:
        if size + len(line) > LIST_MAX_CHARS:
            out.append("…")
            break
        out.append(line)
        size += len(line) + 1
    return "\n".join(out)


def badwords_text(db: Session, text: str, language: str = "de") -> str:
    """Gefundene Bad-Words der Anforderung (ohne KI) und die aktive Liste."""
    head = _HEAD[_lang(language)]
    entries = _entries(db, "badword", language)
    hits = review_lists.find_badwords(text or "", entries)
    found: List[str] = []
    for h in hits:
        line = f"- „{h.text}“" + (f": {h.hint}" if h.hint else "")
        if line not in found:
            found.append(line)
    parts = [f"{head['found']}:", "\n".join(found) if found else head["none_found"], "",
             f"{head['list']}:"]
    parts.append(_cap([f"- {e.term}" + (f": {e.hint}" if e.hint else "") for e in entries]) or head["empty"])
    return "\n".join(parts)


def checklist_text(db: Session, language: str = "de") -> str:
    entries = _entries(db, "check", language)
    return _cap([f"- {e.term}" + (f": {e.hint}" if e.hint else "") for e in entries]) or _HEAD[_lang(language)]["empty"]


def placeholders(db: Session, text: str, item_type: Optional[str], language: str = "de") -> Dict[str, str]:
    """Werte fuer {kriterien}, {badwords} und {checkliste}."""
    from .items import detect_type
    kind = item_type or detect_type(text)
    return {"kriterien": criteria_text(kind, language), "badwords": badwords_text(db, text, language),
            "checkliste": checklist_text(db, language)}
