"""Agenten-Kette: Rollen, Platzhalter, Standard-Prompts (DE/EN) und Pruefung einer Kette.

Eine Kette besteht aus Schritten mit einer Rolle:
- ``analyst``  erstellt aus der Anforderung einen Entwurf (Kategorien, Werte, offene Fragen),
- ``critic``   prueft den aktuellen Entwurf kritisch,
- ``merger``   fuehrt Entwurf und Kritik zu einem bereinigten Ergebnis (JSON) zusammen.

Regeln: Die Kette beginnt mit einem Analysten, enthaelt mindestens einen Kritiker und endet mit
einem Zusammenfuehrer. Platzhalter in geschweiften Klammern werden beim Ausfuehren ersetzt;
andere geschweifte Klammern (z. B. ein JSON-Beispiel im Prompt) bleiben unveraendert.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional

ROLES = ("analyst", "critic", "merger")
MAX_STEPS = 10
MAX_PROMPT_CHARS = 20000

# Platzhalter -> Bedeutung (die Beschreibung zeigt die Oberflaeche uebersetzt an)
PLACEHOLDERS = ("anforderung", "datenklassen", "entwurf", "kritik", "verlauf", "sprache")

_PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z_äöüÄÖÜß]+)\}")

LANGUAGE_NAMES = {"de": "Deutsch", "en": "English"}


class ChainInvalid(Exception):
    """Kette verletzt eine Regel; ``reason`` ist ein fester Code fuer die Oberflaeche."""

    def __init__(self, reason: str, detail: str = "", step: Optional[int] = None):
        super().__init__(reason)
        self.reason = reason
        self.detail = detail
        self.step = step


@dataclass
class StepSpec:
    role: str
    prompt_de: str
    prompt_en: str
    name: str = ""
    provider_id: Optional[int] = None
    max_tokens: int = 4096

    def prompt(self, language: str) -> str:
        return self.prompt_en if language == "en" else self.prompt_de


# ---------------------------------------------------------------------------
# Standard-Prompts
# ---------------------------------------------------------------------------

_JSON_FORMAT = (
    '{"categories": [{"name": "…", "source": "…", "values": '
    '[{"value": "…", "kind": "valid|invalid|boundary", "source": "…"}]}], "questions": ["…"]}'
)

ANALYST_DE = """Du bist ein erfahrener Testanalyst und arbeitest mit der Klassifikationsbaum-Methode.
Analysiere die Anforderung und leite die testrelevanten Kategorien (Einflussgrößen) mit ihren Werten (Äquivalenzklassen) ab.
Berücksichtige gültige und ungültige Klassen sowie Grenzwerte. Nutze die vorhandenen Datenklassen als Ideengeber für typische Fehler- und Grenzwerte, aber nur, wo sie zur Anforderung passen.

Anforderung:
{anforderung}

Vorhandene Datenklassen:
{datenklassen}

Gib für jede Kategorie an: Name, Werte (jeweils gültig, ungültig oder Grenzwert) und die Textstelle der Anforderung, auf die du dich stützt.
Erfinde nichts, was nicht aus der Anforderung folgt. Nenne Unklarheiten als offene Fragen.
Antworte auf {sprache}."""

ANALYST_EN = """You are an experienced test analyst working with the classification tree method.
Analyse the requirement and derive the test-relevant categories (influencing factors) with their values (equivalence classes).
Consider valid and invalid classes as well as boundary values. Use the existing data classes as a source of ideas for typical error and boundary values, but only where they fit the requirement.

Requirement:
{anforderung}

Existing data classes:
{datenklassen}

For each category state: name, values (each valid, invalid or boundary) and the passage of the requirement it is based on.
Do not invent anything that does not follow from the requirement. List ambiguities as open questions.
Answer in {sprache}."""

CRITIC_DE = """Du bist ein kritischer Testexperte und prüfst den Analyse-Entwurf eines Kollegen gegen die Anforderung.
Prüfe insbesondere:
- Fehlen Kategorien, Werte, ungültige Klassen oder Grenzwerte?
- Gibt es Werte, die sich überschneiden, nicht testbar sind oder nicht durch die Anforderung gedeckt sind (erfunden)?
- Sind die Namen eindeutig und verständlich?
- Sind die angegebenen Textstellen korrekt?

Anforderung:
{anforderung}

Entwurf:
{entwurf}

Liste deine Einwände als nummerierte Punkte, jeweils mit einem konkreten Verbesserungsvorschlag. Ist der Entwurf in Ordnung, schreibe das ausdrücklich.
Antworte auf {sprache}."""

CRITIC_EN = """You are a critical test expert reviewing a colleague's analysis draft against the requirement.
Check in particular:
- Are categories, values, invalid classes or boundary values missing?
- Are there values that overlap, cannot be tested or are not covered by the requirement (invented)?
- Are the names unambiguous and understandable?
- Are the quoted passages correct?

Requirement:
{anforderung}

Draft:
{entwurf}

List your objections as numbered points, each with a concrete suggestion for improvement. If the draft is fine, say so explicitly.
Answer in {sprache}."""

MERGER_DE = """Du führst den Entwurf und die Kritik zu einem bereinigten Endergebnis zusammen.
Übernimm berechtigte Kritik und verwirf unbegründete Einwände. Erfinde nichts, was nicht aus der Anforderung folgt; Annahmen gehören zu den offenen Fragen.
Gib bei jeder Kategorie und jedem Wert die Textstelle der Anforderung als wörtliches Zitat an ("source").

Anforderung:
{anforderung}

Entwurf:
{entwurf}

Kritik:
{kritik}

Antworte ausschließlich mit JSON in diesem Format, Texte auf {sprache}:
""" + _JSON_FORMAT

MERGER_EN = """You merge the draft and the critique into a cleaned-up final result.
Adopt justified criticism and discard unfounded objections. Do not invent anything that does not follow from the requirement; assumptions belong to the open questions.
For every category and value give the passage of the requirement as a verbatim quote ("source").

Requirement:
{anforderung}

Draft:
{entwurf}

Critique:
{kritik}

Answer only with JSON in this format, texts in {sprache}:
""" + _JSON_FORMAT

DEFAULT_PROMPTS: Dict[str, Dict[str, str]] = {
    "analyst": {"de": ANALYST_DE, "en": ANALYST_EN},
    "critic": {"de": CRITIC_DE, "en": CRITIC_EN},
    "merger": {"de": MERGER_DE, "en": MERGER_EN},
}

DEFAULT_MAX_TOKENS = {"analyst": 4096, "critic": 2048, "merger": 4096}


def default_step(role: str) -> StepSpec:
    return StepSpec(role=role, prompt_de=DEFAULT_PROMPTS[role]["de"], prompt_en=DEFAULT_PROMPTS[role]["en"],
                    max_tokens=DEFAULT_MAX_TOKENS[role])


def default_chain() -> List[StepSpec]:
    """Vorlage: Analyst -> Kritiker -> Zusammenfuehrer."""
    return [default_step(r) for r in ROLES]


# ---------------------------------------------------------------------------
# Platzhalter und Pruefung
# ---------------------------------------------------------------------------

def placeholders_in(text: str) -> List[str]:
    return _PLACEHOLDER_RE.findall(text or "")


def render(template: str, values: Dict[str, str]) -> str:
    """Ersetzt nur bekannte Platzhalter; alles andere bleibt stehen."""
    def sub(m: re.Match) -> str:
        key = m.group(1)
        return values.get(key, m.group(0)) if key in PLACEHOLDERS else m.group(0)
    return _PLACEHOLDER_RE.sub(sub, template)


def validate_chain(steps: List[StepSpec]) -> None:
    if not steps:
        raise ChainInvalid("empty")
    if len(steps) > MAX_STEPS:
        raise ChainInvalid("too_many_steps", str(MAX_STEPS))
    for i, s in enumerate(steps):
        if s.role not in ROLES:
            raise ChainInvalid("unknown_role", s.role, i)
        for text in (s.prompt_de, s.prompt_en):
            if not (text or "").strip():
                raise ChainInvalid("empty_prompt", "", i)
            if len(text) > MAX_PROMPT_CHARS:
                raise ChainInvalid("prompt_too_long", str(MAX_PROMPT_CHARS), i)
            unknown = sorted({p for p in placeholders_in(text) if p not in PLACEHOLDERS})
            if unknown:
                raise ChainInvalid("unknown_placeholder", ", ".join("{" + u + "}" for u in unknown), i)
    if steps[0].role != "analyst":
        raise ChainInvalid("first_not_analyst", "", 0)
    if not any(s.role == "critic" for s in steps):
        raise ChainInvalid("no_critic")
    if steps[-1].role != "merger":
        raise ChainInvalid("last_not_merger", "", len(steps) - 1)
    # Die Anforderung muss mindestens einmal (in beiden Sprachen) an die KI gehen
    for lang in ("de", "en"):
        if not any("anforderung" in placeholders_in(s.prompt(lang)) for s in steps):
            raise ChainInvalid("no_requirement", lang)
