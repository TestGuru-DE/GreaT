"""Review-Listen: Bad-Words (missverstaendliche Woerter) und Checkliste typischer Schwachstellen.

Die mitgelieferten Eintraege sind eigene Formulierungen. Sie werden beim ersten Start einmal
angelegt; geloeschte Eintraege kommen erst nach dem Zuruecksetzen der Datenbank oder ueber
"Standard ergaenzen" wieder.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List

from sqlalchemy.orm import Session

from ..models import AppState
from ..models.review import ReviewListEntry

KINDS = ("badword", "check")
LANGUAGES = ("de", "en")
LISTS_VERSION = "1"
_STATE_KEY = "review_lists_version"

# (Begriff, Hinweis). "*" am Ende: beliebige Wortendung ("üblich*" trifft "übliche", "üblichen").
BADWORDS = {
    "de": [
        ("üblich*", "Wessen Gewohnheit? Konkreten Wert oder die Quelle (Norm, Dokument) nennen."),
        ("ähnlich*", "Worin ähnlich? Die gemeinsamen und die abweichenden Merkmale aufzählen."),
        ("so wie", "Bezug unklar: Was genau wird übernommen, was nicht?"),
        ("wie bisher", "Das bisherige Verhalten ist nicht beschrieben. Beschreiben oder auf eine Fundstelle verweisen."),
        ("vergleichbar*", "Vergleichbar womit und in welcher Eigenschaft?"),
        ("vergleichsweise", "Vergleich ohne Bezugsgröße. Messbaren Wert angeben."),
        ("angemessen*", "Wer entscheidet, was angemessen ist? Grenzwert oder Kriterium festlegen."),
        ("ausreichend*", "Wie viel reicht? Mindestwert mit Einheit angeben."),
        ("möglichst", "Ziel ohne Untergrenze. Welcher Wert muss mindestens erreicht werden?"),
        ("schnell*", "Nicht messbar. Zeit mit Einheit und Messbedingung angeben."),
        ("zeitnah", "Nicht messbar. Frist angeben."),
        ("sofort", "Wie schnell ist sofort? Frist angeben."),
        ("benutzerfreundlich*", "Nicht prüfbar. Konkrete Eigenschaften oder Akzeptanzkriterien nennen."),
        ("intuitiv*", "Nicht prüfbar. Woran soll man es messen (Aufgabe, Zeit, Fehlerquote)?"),
        ("einfach*", "Für wen einfach? Prüfbares Kriterium nennen."),
        ("modern*", "Modern ist eine Momentaufnahme. Konkrete Merkmale oder Vorgaben nennen."),
        ("flexibel*", "Welche Änderungen sollen ohne Umbau möglich sein?"),
        ("robust*", "Gegen welche Störungen? Fehlerfälle und erwartetes Verhalten nennen."),
        ("performant*", "Nicht messbar. Antwortzeit, Durchsatz oder Last mit Werten angeben."),
        ("effizient*", "Effizient in Bezug worauf? Messgröße und Zielwert nennen."),
        ("optimal*", "Optimal nach welchem Maßstab?"),
        ("mach es gut", "Kein Kriterium. Beschreiben, woran ein gutes Ergebnis erkennbar ist."),
        ("gut", "Bewertung ohne Maßstab. Prüfbares Kriterium nennen."),
        ("gegebenenfalls", "Unter welcher Bedingung? Bedingung ausformulieren."),
        ("ggf.", "Unter welcher Bedingung? Bedingung ausformulieren."),
        ("eventuell", "Gilt es oder nicht? Bedingung oder Entscheidung festhalten."),
        ("bei Bedarf", "Wer stellt den Bedarf fest, und woran?"),
        ("usw.", "Offene Aufzählung. Alle Fälle nennen oder die Regel dahinter beschreiben."),
        ("etc.", "Offene Aufzählung. Alle Fälle nennen oder die Regel dahinter beschreiben."),
        ("und so weiter", "Offene Aufzählung. Alle Fälle nennen oder die Regel dahinter beschreiben."),
        ("u. a.", "Offene Aufzählung. Welche weiteren Fälle gibt es?"),
        ("in der Regel", "Und die Ausnahmen? Ausnahmefälle und ihr Verhalten beschreiben."),
        ("normalerweise", "Und die Ausnahmen? Ausnahmefälle und ihr Verhalten beschreiben."),
        ("meistens", "Und die anderen Fälle? Ausnahmen beschreiben."),
        ("grundsätzlich", "Klingt nach Ausnahmen. Welche gibt es?"),
        ("sollte", "Pflicht oder Wunsch? Verbindlichkeit klar ausdrücken (muss, soll, kann)."),
        ("könnte", "Pflicht oder Wunsch? Verbindlichkeit klar ausdrücken."),
        ("entsprechend*", "Entsprechend wem oder was? Bezug ausdrücklich nennen."),
        ("geeignet*", "Wer entscheidet über die Eignung? Kriterium angeben."),
        ("einige", "Wie viele genau?"),
        ("viele", "Wie viele genau?"),
        ("wenige", "Wie viele genau?"),
        ("regelmäßig*", "In welchem Abstand?"),
        ("TBD", "Offener Punkt. Klären, bevor getestet wird."),
        ("TODO", "Offener Punkt. Klären, bevor getestet wird."),
        ("noch zu klären", "Offener Punkt. Klären, bevor getestet wird."),
    ],
    "en": [
        ("usual*", "Whose habit? Give a concrete value or the source (standard, document)."),
        ("similar*", "Similar in what way? List the shared and the differing properties."),
        ("like before", "The previous behaviour is not described. Describe it or reference where it is."),
        ("as before", "The previous behaviour is not described. Describe it or reference where it is."),
        ("comparabl*", "Comparable to what, and in which property?"),
        ("relatively", "Comparison without a reference. Give a measurable value."),
        ("appropriate*", "Who decides what is appropriate? Set a limit or criterion."),
        ("adequate*", "How much is adequate? Give a minimum with its unit."),
        ("sufficient*", "How much is sufficient? Give a minimum with its unit."),
        ("as possible", "Goal without a lower bound. Which value must be reached at least?"),
        ("fast", "Not measurable. Give a time with unit and measuring conditions."),
        ("quick*", "Not measurable. Give a time with unit and measuring conditions."),
        ("immediately", "How fast is immediately? Give a deadline."),
        ("user-friendly", "Not testable. Name concrete properties or acceptance criteria."),
        ("intuitive*", "Not testable. How will it be measured (task, time, error rate)?"),
        ("easy", "Easy for whom? Give a testable criterion."),
        ("simple", "Simple for whom? Give a testable criterion."),
        ("modern", "Modern is a snapshot. Name concrete properties or requirements."),
        ("flexible", "Which changes must be possible without rework?"),
        ("robust", "Against which disturbances? Name failure cases and the expected behaviour."),
        ("efficient*", "Efficient with respect to what? Name the measure and the target value."),
        ("optimal*", "Optimal by which measure?"),
        ("state of the art", "A snapshot. Name concrete properties or standards."),
        ("good", "A judgement without a measure. Give a testable criterion."),
        ("if necessary", "Under which condition? Spell out the condition."),
        ("if needed", "Who decides it is needed, and how?"),
        ("as required", "Required by whom? Spell out the condition."),
        ("etc.", "Open list. Name all cases or describe the rule behind them."),
        ("and so on", "Open list. Name all cases or describe the rule behind them."),
        ("normally", "And the exceptions? Describe exceptional cases and their behaviour."),
        ("usually", "And the exceptions? Describe exceptional cases and their behaviour."),
        ("typically", "And the other cases? Describe the exceptions."),
        ("generally", "Sounds like exceptions. Which ones?"),
        ("should", "Mandatory or optional? State the obligation clearly (shall, should, may)."),
        ("could", "Mandatory or optional? State the obligation clearly."),
        ("some", "How many exactly?"),
        ("several", "How many exactly?"),
        ("many", "How many exactly?"),
        ("few", "How many exactly?"),
        ("regularly", "At what interval?"),
        ("TBD", "Open point. Resolve it before testing."),
        ("TODO", "Open point. Resolve it before testing."),
        ("to be clarified", "Open point. Resolve it before testing."),
    ],
}

CHECKS = {
    "de": [
        ("Handelnder fehlt", "Wer tut etwas? Sätze im Passiv ohne Akteur („Die Daten werden geprüft.“) lassen offen, ob System, Nutzer oder Dritter handelt."),
        ("Fehler- und Ausnahmefälle fehlen", "Was passiert bei ungültiger Eingabe, Abbruch, Zeitüberschreitung, fehlender Berechtigung oder ausgefallenem Nachbarsystem?"),
        ("Grenzen und Einheiten unklar", "Wertebereiche, Ober- und Untergrenzen (einschließlich oder ausschließlich), Einheiten, Genauigkeit und Rundung."),
        ("Fallunterscheidung unvollständig", "Für jede Bedingung auch den Sonst-Fall klären. Überschneiden sich Fälle oder bleiben Lücken?"),
        ("Zustände und Reihenfolge unklar", "Vorbedingungen, Nachbedingungen, erlaubte Zustandswechsel und die Reihenfolge der Schritte."),
        ("Unklare Bezüge", "Wörter wie „es“, „dieser“, „der Wert“ oder „die Daten“ ohne eindeutigen Bezug."),
        ("Mehrere Anforderungen in einer", "Mit „und“ oder „oder“ verbundene Aussagen getrennt formulieren, damit jede einzeln geprüft werden kann."),
        ("Widersprüche", "Aussagen, die sich innerhalb der Anforderung oder mit Akzeptanzkriterien widersprechen."),
        ("Nicht prüfbar", "Gibt es ein messbares Abnahmekriterium? Lässt sich ein Test mit eindeutigem erwarteten Ergebnis ableiten?"),
        ("Lösung statt Ziel", "Die Anforderung schreibt eine Umsetzung vor, ohne das zugrunde liegende Ziel zu nennen."),
        ("Begriffe nicht definiert", "Fachbegriffe ohne Erklärung oder derselbe Sachverhalt unter verschiedenen Namen."),
        ("Rollen und Rechte fehlen", "Wer darf die Funktion nutzen, wer nicht, und was sieht wer?"),
        ("Nichtfunktionale Anforderungen fehlen", "Wo relevant: Antwortzeit, Last, Verfügbarkeit, Sicherheit, Datenschutz, Barrierefreiheit."),
        ("Daten unklar", "Formate, Pflichtfelder, Herkunft der Daten, Plausibilitätsprüfungen und Aufbewahrung."),
        ("Verneinungen", "Doppelte oder verschachtelte Verneinungen sind fehleranfällig. Positiv formulieren."),
        ("Offene Punkte", "Platzhalter wie TBD, TODO, „noch zu klären“ oder Fragezeichen im Text."),
    ],
    "en": [
        ("Missing actor", "Who does something? Passive sentences without an actor (\"The data is checked.\") leave open whether the system, the user or a third party acts."),
        ("Missing error and exception cases", "What happens on invalid input, cancellation, timeout, missing permission or a failed neighbouring system?"),
        ("Unclear limits and units", "Value ranges, upper and lower bounds (inclusive or exclusive), units, precision and rounding."),
        ("Incomplete case distinction", "For every condition, clarify the otherwise case too. Do cases overlap or leave gaps?"),
        ("Unclear states and order", "Preconditions, postconditions, allowed state changes and the order of steps."),
        ("Unclear references", "Words like \"it\", \"this\", \"the value\" or \"the data\" without a clear referent."),
        ("Several requirements in one", "Split statements joined by \"and\" or \"or\" so that each can be checked on its own."),
        ("Contradictions", "Statements that contradict each other within the requirement or with acceptance criteria."),
        ("Not testable", "Is there a measurable acceptance criterion? Can a test with a clear expected result be derived?"),
        ("Solution instead of goal", "The requirement prescribes an implementation without naming the underlying goal."),
        ("Undefined terms", "Domain terms without explanation, or the same thing under different names."),
        ("Missing roles and permissions", "Who may use the function, who may not, and who sees what?"),
        ("Missing non-functional requirements", "Where relevant: response time, load, availability, security, data protection, accessibility."),
        ("Unclear data", "Formats, mandatory fields, origin of the data, plausibility checks and retention."),
        ("Negations", "Double or nested negations are error-prone. Phrase them positively."),
        ("Open points", "Placeholders such as TBD, TODO, \"to be clarified\" or question marks in the text."),
    ],
}


def defaults(kind: str, language: str) -> list[tuple[str, str]]:
    return list((BADWORDS if kind == "badword" else CHECKS).get(language, []))


def add_missing_defaults(db: Session, kind: str, language: str) -> int:
    """Mitgelieferte Eintraege ergaenzen, deren Begriff in der Liste fehlt. Returns: Anzahl neuer Eintraege."""
    rows = db.query(ReviewListEntry).filter(ReviewListEntry.kind == kind, ReviewListEntry.language == language)
    have = {r.term.strip().lower() for r in rows}
    pos = max((r.position for r in rows), default=-1) + 1
    added = 0
    for term, hint in defaults(kind, language):
        if term.lower() in have:
            continue
        db.add(ReviewListEntry(kind=kind, language=language, term=term, hint=hint, origin="default", position=pos))
        pos += 1
        added += 1
    return added


def seed_review_lists(db: Session, force: bool = False) -> None:
    """Beim ersten Start (oder nach dem Zuruecksetzen) die mitgelieferten Listen anlegen."""
    state = db.get(AppState, _STATE_KEY)
    if not force and state is not None and state.value == LISTS_VERSION:
        return
    for kind in KINDS:
        for language in LANGUAGES:
            add_missing_defaults(db, kind, language)
    if state is None:
        db.add(AppState(key=_STATE_KEY, value=LISTS_VERSION))
    else:
        state.value = LISTS_VERSION
    db.commit()


# --- Bad-Words im Text finden ---------------------------------------------------------------

@dataclass
class Hit:
    start: int
    end: int
    text: str
    entry_id: int
    term: str
    hint: str


def _pattern(term: str) -> re.Pattern | None:
    raw = term.strip()
    wildcard = raw.endswith("*")
    raw = raw.rstrip("*").strip()
    if not raw:
        return None
    body = r"\s+".join(re.escape(part) for part in raw.split())
    # Wortgrenzen nur dort, wo der Begriff mit einem Wortzeichen beginnt oder endet ("ggf." endet mit Punkt)
    left = r"(?<!\w)" if re.match(r"\w", raw) else ""
    right = r"\w*" if wildcard else (r"(?!\w)" if re.search(r"\w$", raw) else "")
    return re.compile(left + body + right, re.IGNORECASE)


def find_badwords(text: str, entries: Iterable[ReviewListEntry]) -> List[Hit]:
    """Alle Fundstellen aktiver Bad-Words; bei Ueberlappung gewinnt der laengere Treffer."""
    hits: List[Hit] = []
    for e in entries:
        if not e.active or e.kind != "badword":
            continue
        pat = _pattern(e.term)
        if pat is None:
            continue
        for m in pat.finditer(text or ""):
            hits.append(Hit(m.start(), m.end(), m.group(0), e.id, e.term, e.hint))
    hits.sort(key=lambda h: (h.start, -(h.end - h.start)))
    out: List[Hit] = []
    for h in hits:
        if out and h.start < out[-1].end:
            continue
        out.append(h)
    return out
