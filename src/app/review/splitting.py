"""Story-Splitting: Muster zum Zerlegen grosser User Stories und Texte fuer die Platzhalter.

Die Muster folgen bekannten Aufteilungsmustern fuer User Stories (u. a. nach Richard Lawrence,
"Patterns for Splitting User Stories"). Beschreibungen hier in eigenen Worten.

Platzhalter der Kette ``split``:
- ``{muster}``  Muster mit Schluessel und Erklaerung; gibt der Nutzer Muster vor, stehen sie vorne
- ``{invest}``  INVEST-Kriterien mit Schluessel und Erklaerung

Der Ergebnisbaum hat hoechstens drei Ebenen: die Ausgangs-Story (Epic), Stories und kleine Stories.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

from . import criteria

PATTERNS = ("workflow", "operations", "rules", "data", "interfaces", "simple_first", "effort_first",
            "nonfunctional", "spike")
OTHER = "other"
MAX_LEVEL = 2          # Ebenen unterhalb der Ausgangs-Story

_TEXT: Dict[str, Dict[str, Tuple[str, str]]] = {
    "de": {
        "workflow": ("Workflow-Schritte",
                     "je Schritt eines Ablaufs eine Story; zuerst ein schmaler Durchstich von Anfang bis Ende, "
                     "danach die Schritte dazwischen ausbauen"),
        "operations": ("Operationen",
                       "je Tätigkeit eine Story, z. B. anlegen, anzeigen, ändern, löschen (CRUD) oder "
                       "„verwalten“ in einzelne Handlungen auflösen"),
        "rules": ("Varianten von Geschäftsregeln",
                  "eine Story für die einfache Regel, weitere für zusätzliche Regeln, Ausnahmen und Sonderfälle"),
        "data": ("Datenvarianten",
                 "zuerst eine Datenart, ein Format oder ein Teil der Daten, weitere Varianten in eigenen Stories"),
        "interfaces": ("Schnittstellen und Eingabewege",
                       "zuerst ein Kanal, eine Oberfläche oder ein Gerät, weitere Kanäle und Oberflächen später"),
        "simple_first": ("Einfacher Kern zuerst",
                         "die einfachste nützliche Variante zuerst, Ausbau und Komfort in weiteren Stories"),
        "effort_first": ("Größter Aufwand zuerst",
                         "den aufwendigsten oder riskantesten Teil zuerst, die übrigen Fälle bauen darauf auf"),
        "nonfunctional": ("Nichtfunktionale Anteile später",
                          "erst die Funktion, dann Leistung, Sicherheit, Bedienbarkeit usw. als eigene Stories"),
        "spike": ("Spike",
                  "nur wenn Wissen fehlt: eine zeitlich begrenzte Klärung zuerst, danach neu zerlegen; letzte Möglichkeit"),
        "other": ("Sonstiges", "passt zu keinem Muster"),
    },
    "en": {
        "workflow": ("Workflow steps",
                     "one story per step of a flow; first a thin slice from start to end, then build out the steps in between"),
        "operations": ("Operations",
                       "one story per activity, e.g. create, view, change, delete (CRUD), or break \"manage\" "
                       "into single actions"),
        "rules": ("Business rule variations",
                  "one story for the simple rule, more for additional rules, exceptions and special cases"),
        "data": ("Data variations",
                 "first one kind of data, one format or part of the data, further variations in their own stories"),
        "interfaces": ("Interfaces and input channels",
                       "first one channel, user interface or device, further channels and interfaces later"),
        "simple_first": ("Simple core first",
                         "the simplest useful variant first, extensions and convenience in further stories"),
        "effort_first": ("Major effort first",
                         "the most complex or risky part first, the other cases build on it"),
        "nonfunctional": ("Non-functional aspects later",
                          "function first, then performance, security, usability etc. as their own stories"),
        "spike": ("Spike",
                  "only when knowledge is missing: a time-boxed investigation first, then split again; last resort"),
        "other": ("Other", "fits no pattern"),
    },
}

_HEAD = {
    "de": {"preset": "Vom Nutzer vorgegeben, bevorzugt verwenden", "all": "Muster", "more": "Weitere Muster"},
    "en": {"preset": "Given by the user, use preferably", "all": "Patterns", "more": "Further patterns"},
}


def _lang(language: str) -> str:
    return language if language in _TEXT else "de"


def normalize_pattern(value: object) -> str:
    v = str(value or "").strip().lower()
    return v if v in PATTERNS else OTHER


def clean_patterns(values: Iterable[object]) -> List[str]:
    """Nur bekannte Muster, ohne Doppelte, in der gegebenen Reihenfolge."""
    out: List[str] = []
    for v in values or []:
        p = str(v or "").strip().lower()
        if p in PATTERNS and p not in out:
            out.append(p)
    return out


def label(pattern: str, language: str = "de") -> str:
    t = _TEXT[_lang(language)]
    return t.get(pattern, t[OTHER])[0]


def patterns_text(preset: List[str], language: str = "de") -> str:
    lang = _lang(language)
    t, head = _TEXT[lang], _HEAD[lang]

    def line(p: str) -> str:
        return f"- {p} ({t[p][0]}): {t[p][1]}"

    if not preset:
        return "\n".join([head["all"] + ":"] + [line(p) for p in PATTERNS])
    rest = [p for p in PATTERNS if p not in preset]
    return "\n".join([head["preset"] + ":"] + [line(p) for p in preset] + ["", head["more"] + ":"] + [line(p) for p in rest])


def invest_text(language: str = "de") -> str:
    """INVEST-Kriterien wie im KI-Review, ohne ISO 29148."""
    full = criteria.criteria_text("user_story", language).split("\n")
    keys = {f"- {k} " for k in criteria.INVEST}
    return "\n".join(x for x in full if any(x.startswith(k) for k in keys))


def placeholders(preset: List[str], language: str = "de") -> Dict[str, str]:
    """Werte fuer {muster} und {invest}."""
    return {"muster": patterns_text(preset, language), "invest": invest_text(language)}
