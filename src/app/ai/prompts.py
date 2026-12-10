"""Agenten-Kette: Rollen, Platzhalter, Standard-Prompts (DE/EN) und Pruefung einer Kette.

Eine Kette besteht aus Schritten mit einer Rolle:
- ``analyst``  erstellt aus der Anforderung einen Entwurf (Kategorien, Werte, offene Fragen),
- ``critic``   prueft den aktuellen Entwurf kritisch,
- ``merger``   fuehrt Entwurf und Kritik zu einem bereinigten Ergebnis (JSON) zusammen.

Es gibt zwei Ketten mit eigenen Prompts:
- ``values`` leitet Kategorien, Werte und Unterklassen ab,
- ``rules`` leitet auf Basis der angenommenen Kategorien/Werte Constraints und eine Entscheidungstabelle ab.

Regeln: Die Kette beginnt mit einem Analysten, enthaelt mindestens einen Kritiker und endet mit
einem Zusammenfuehrer. Platzhalter in geschweiften Klammern werden beim Ausfuehren ersetzt;
andere geschweifte Klammern (z. B. ein JSON-Beispiel im Prompt) bleiben unveraendert.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional

ROLES = ("analyst", "critic", "merger")
CHAINS = ("values", "rules", "review", "split")
MAX_STEPS = 10
MAX_PROMPT_CHARS = 20000

# Platzhalter -> Bedeutung (die Beschreibung zeigt die Oberflaeche uebersetzt an)
PLACEHOLDERS = ("anforderung", "datenklassen", "kategorien", "entwurf", "kritik", "verlauf", "sprache",
                "kriterien", "badwords", "checkliste", "muster", "invest")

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
    '[{"value": "…", "kind": "valid|invalid", "source": "…", '
    '"children": [{"value": "…", "kind": "valid|invalid", "source": "…"}]}], '
    '"boundaries": [{"value": "…", "kind": "valid|invalid", "source": "…"}]}], "questions": ["…"]}'
)

ANALYST_DE = """Du bist ein erfahrener Testanalyst und arbeitest mit der Klassifikationsbaum-Methode.
Analysiere die Anforderung und leite die testrelevanten Kategorien (Einflussgrößen) ab. Trenne je Kategorie streng zwei Gruppen:
1. Äquivalenzklassen für fachliche Kombinationen (z. B. Land X mit Gewicht Y ergibt Porto Z): gültige und ungültige Klassen, als Klassen bzw. Bereiche benannt (z. B. „über 0 bis 2 kg“, „leer“, „keine Zahl“), nicht als einzelne Zahlenwerte.
2. Grenzwerte zur Prüfung der Wertebereiche: nur wenn die Anforderung Bereiche nennt (Zahlen, Beträge, Zeiten, Datumswerte, Textlängen, Mengen). Je Bereichsgrenze der Wert auf der Grenze und direkt daneben (z. B. bei „über 0 bis einschließlich 2 kg“: 0 kg, 0,01 kg, 2 kg, 2,01 kg), jeweils als innerhalb (gültig) oder außerhalb (ungültig). Randwerte wie -1, 0 oder zu hohe Werte gehören hierher, nicht zu den Äquivalenzklassen. Ohne solche Bereiche keine Grenzwerte.
Nutze die vorhandenen Datenklassen als Ideengeber für typische Fehler- und Grenzwerte, aber nur, wo sie zur Anforderung passen.

Anforderung:
{anforderung}

Vorhandene Datenklassen:
{datenklassen}

Gib für jede Kategorie an: Name, Äquivalenzklassen (gültig oder ungültig), Grenzwerte (innerhalb oder außerhalb) und die Textstelle der Anforderung, auf die du dich stützt.
Erfinde nichts, was nicht aus der Anforderung folgt. Nenne Unklarheiten als offene Fragen.
Fasse dich kurz: Stichpunkte, je Wert eine Zeile, keine Tabellen, keine Einleitung, die Anforderung nicht wiederholen.
Antworte auf {sprache}."""

ANALYST_EN = """You are an experienced test analyst working with the classification tree method.
Analyse the requirement and derive the test-relevant categories (influencing factors). For each category strictly separate two groups:
1. Equivalence classes for business combinations (e.g. country X with weight Y gives postage Z): valid and invalid classes, named as classes or ranges (e.g. "over 0 up to 2 kg", "empty", "not a number"), not as single numbers.
2. Boundary values to check the value ranges: only if the requirement names ranges (numbers, amounts, times, dates, text lengths, quantities). For each range limit the value on the limit and right next to it (e.g. for "over 0 up to and including 2 kg": 0 kg, 0.01 kg, 2 kg, 2.01 kg), each inside (valid) or outside (invalid). Edge values such as -1, 0 or values that are too high belong here, not to the equivalence classes. Without such ranges, no boundary values.
Use the existing data classes as a source of ideas for typical error and boundary values, but only where they fit the requirement.

Requirement:
{anforderung}

Existing data classes:
{datenklassen}

For each category state: name, equivalence classes (valid or invalid), boundary values (inside or outside) and the passage of the requirement it is based on.
Do not invent anything that does not follow from the requirement. List ambiguities as open questions.
Be brief: bullet points, one line per value, no tables, no introduction, do not repeat the requirement.
Answer in {sprache}."""

CRITIC_DE = """Du bist ein kritischer Testexperte und prüfst den Analyse-Entwurf eines Kollegen gegen die Anforderung.
Prüfe insbesondere:
- Fehlen Kategorien, Werte, ungültige Klassen oder Grenzwerte?
- Sind Äquivalenzklassen und Grenzwerte sauber getrennt? Einzelne Randwerte (z. B. 0, -1, 2,01 kg) gehören zu den Grenzwerten, Klassen zu den Äquivalenzklassen; Grenzwerte nur, wenn die Anforderung Bereiche nennt.
- Gibt es Werte, die sich überschneiden, nicht testbar sind oder nicht durch die Anforderung gedeckt sind (erfunden)?
- Sind die Namen eindeutig und verständlich?
- Sind die angegebenen Textstellen korrekt?

Anforderung:
{anforderung}

Entwurf:
{entwurf}

Liste höchstens 10 Einwände als nummerierte Punkte, je ein bis zwei Sätze mit einem konkreten Verbesserungsvorschlag. Wiederhole den Entwurf nicht. Ist der Entwurf in Ordnung, schreibe das ausdrücklich.
Antworte auf {sprache}."""

CRITIC_EN = """You are a critical test expert reviewing a colleague's analysis draft against the requirement.
Check in particular:
- Are categories, values, invalid classes or boundary values missing?
- Are equivalence classes and boundary values cleanly separated? Single edge values (e.g. 0, -1, 2.01 kg) belong to the boundary values, classes to the equivalence classes; boundary values only if the requirement names ranges.
- Are there values that overlap, cannot be tested or are not covered by the requirement (invented)?
- Are the names unambiguous and understandable?
- Are the quoted passages correct?

Requirement:
{anforderung}

Draft:
{entwurf}

List at most 10 objections as numbered points, one or two sentences each with a concrete suggestion for improvement. Do not repeat the draft. If the draft is fine, say so explicitly.
Answer in {sprache}."""

MERGER_DE = """Du führst den Entwurf und die Kritik zu einem bereinigten Endergebnis zusammen.
Übernimm berechtigte Kritik und verwirf unbegründete Einwände. Erfinde nichts, was nicht aus der Anforderung folgt; Annahmen gehören zu den offenen Fragen.
Gib bei jeder Kategorie und jedem Wert die Textstelle der Anforderung als wörtliches Zitat an ("source"): ein kurzer Satzteil, Zeichen für Zeichen wie im Text, ohne vorangestellten Verweis wie „AK2:“ und ohne Auslassungspunkte.
"values" enthält nur Äquivalenzklassen (fachliche Kombinationen), "kind" gültig (valid) oder ungültig (invalid). "boundaries" enthält die Grenzwerte der Kategorie, "kind" innerhalb (valid) oder außerhalb (invalid) des Bereichs; nennt die Anforderung für die Kategorie keinen Bereich, lass "boundaries" weg. Kein Wert steht in beiden Listen.
Unterscheidet die Anforderung innerhalb einer Äquivalenzklasse weiter (z. B. gültig → Inland/EU), lege die feineren Klassen als "children" an; sonst lass "children" weg.

Anforderung:
{anforderung}

Entwurf:
{entwurf}

Kritik:
{kritik}

Antworte ausschließlich mit kompaktem JSON (ohne Einrückung und Zeilenumbrüche) in diesem Format, Texte auf {sprache}:
""" + _JSON_FORMAT

MERGER_EN = """You merge the draft and the critique into a cleaned-up final result.
Adopt justified criticism and discard unfounded objections. Do not invent anything that does not follow from the requirement; assumptions belong to the open questions.
For every category and value give the passage of the requirement as a verbatim quote ("source"): a short phrase, character for character as in the text, without a leading reference such as "AC2:" and without ellipses.
"values" holds only equivalence classes (business combinations), "kind" valid or invalid. "boundaries" holds the boundary values of the category, "kind" inside (valid) or outside (invalid) the range; if the requirement names no range for the category, omit "boundaries". No value appears in both lists.
If the requirement distinguishes further within an equivalence class (e.g. valid → domestic/EU), add the finer classes as "children"; otherwise omit "children".

Requirement:
{anforderung}

Draft:
{entwurf}

Critique:
{kritik}

Answer only with compact JSON (no indentation or line breaks) in this format, texts in {sprache}:
""" + _JSON_FORMAT

DEFAULT_PROMPTS: Dict[str, Dict[str, str]] = {
    "analyst": {"de": ANALYST_DE, "en": ANALYST_EN},
    "critic": {"de": CRITIC_DE, "en": CRITIC_EN},
    "merger": {"de": MERGER_DE, "en": MERGER_EN},
}

# ---------------------------------------------------------------------------
# Kette "rules": Constraints und Entscheidungstabelle
# ---------------------------------------------------------------------------

_RULES_JSON_FORMAT = (
    '{"constraints": [{"name": "…", "kind": "forbid|implies", '
    '"if": [{"category": "…", "op": "eq|ne|in|not_in", "values": ["…"]}], '
    '"then": [{"category": "…", "op": "eq|ne|in|not_in", "values": ["…"]}], "source": "…"}], '
    '"decision_table": {"causes": [{"name": "…", "source": "…"}], "effects": [{"name": "…", "source": "…"}], '
    '"constraints": [{"type": "E|O|I", "causes": ["…"]}, {"type": "R", "from": "…", "to": "…"}, '
    '{"type": "M", "from": "…", "to": "…"}], '
    '"rules": [{"causes": {"<Ursache>": "ja|nein|-"}, "effects": {"<Wirkung>": "X|-"}, "source": "…"}]}, '
    '"questions": ["…"]}'
)

RULES_ANALYST_DE = """Du bist ein erfahrener Testanalyst. Die Kategorien und Werte (Äquivalenzklassen) der Anforderung sind bereits geprüft; Grenzwerte gehören nicht dazu.
Leite daraus die Abhängigkeiten ab:
- Constraints: Kombinationen, die laut Anforderung unmöglich sind (Verbot), und Wenn-dann-Abhängigkeiten zwischen Werten.
- Entscheidungstabelle (wird ein eigenes Projekt, unabhängig von den Kategorien): Ursachen als kurze Ja/Nein-Bedingungen (z. B. „Ziel ist Deutschland“, „Gewicht bis 2 kg“, „Express gewählt“), Wirkungen als Ergebnisse oder Aktionen (z. B. „Porto 5,00 €“). Welche Kombinationen von Ursachen führen zu welcher Wirkung? Welche Beziehungen gelten zwischen den Ursachen: E (höchstens eine ja), O (genau eine ja), I (mindestens eine ja), R (wenn A ja, dann B ja); zwischen Wirkungen M (Wirkung A unterdrückt Wirkung B)?

Anforderung:
{anforderung}

Geprüfte Kategorien und Werte:
{kategorien}

Für die Constraints verwende ausschließlich diese Kategorien und Werte, mit genau diesen Namen; die Entscheidungstabelle formuliert eigene Bedingungen. Nenne zu jeder Regel die Textstelle, auf die du dich stützt.
Erfinde keine Abhängigkeiten, die nicht aus der Anforderung folgen. Nenne Unklarheiten als offene Fragen.
Fasse dich kurz: Stichpunkte, keine Einleitung, die Anforderung nicht wiederholen.
Antworte auf {sprache}."""

RULES_ANALYST_EN = """You are an experienced test analyst. The categories and values (equivalence classes) of the requirement have already been reviewed; boundary values are not part of them.
Derive the dependencies from them:
- Constraints: combinations that are impossible according to the requirement (forbidden) and if-then dependencies between values.
- Decision table (becomes a project of its own, independent of the categories): causes as short yes/no conditions (e.g. "destination is Germany", "weight up to 2 kg", "express chosen"), effects as results or actions (e.g. "postage 5.00 €"). Which combinations of causes lead to which effect? Which relations hold between the causes: E (at most one yes), O (exactly one yes), I (at least one yes), R (if A yes then B yes); between effects M (effect A suppresses effect B)?

Requirement:
{anforderung}

Reviewed categories and values:
{kategorien}

For the constraints use only these categories and values, with exactly these names; the decision table uses conditions of its own. For every rule give the passage it is based on.
Do not invent dependencies that do not follow from the requirement. List ambiguities as open questions.
Be brief: bullet points, no introduction, do not repeat the requirement.
Answer in {sprache}."""

RULES_CRITIC_DE = """Du bist ein kritischer Testexperte und prüfst die abgeleiteten Regeln eines Kollegen gegen die Anforderung.
Prüfe insbesondere:
- Fehlen Verbote, Abhängigkeiten oder Regelzeilen der Entscheidungstabelle?
- Sind Regeln erfunden oder widersprechen sie sich? Schließt ein Verbot gültige Testfälle aus?
- Verwenden die Constraints nur die vorgegebenen Kategorien und Werte mit genau ihren Namen?
- Sind die Ursachen klare Ja/Nein-Bedingungen und die Wirkungen Ergebnisse? Fehlen Beziehungen E, O, I, R oder M (z. B. sich ausschließende Gewichtsbereiche: O)?

Anforderung:
{anforderung}

Geprüfte Kategorien und Werte:
{kategorien}

Entwurf:
{entwurf}

Liste höchstens 10 Einwände als nummerierte Punkte, je ein bis zwei Sätze mit einem konkreten Verbesserungsvorschlag. Wiederhole den Entwurf nicht. Ist der Entwurf in Ordnung, schreibe das ausdrücklich.
Antworte auf {sprache}."""

RULES_CRITIC_EN = """You are a critical test expert reviewing a colleague's derived rules against the requirement.
Check in particular:
- Are forbidden combinations, dependencies or decision table rows missing?
- Are rules invented or contradictory? Does a prohibition exclude valid test cases?
- Do the constraints use only the given categories and values, with exactly their names?
- Are the causes clear yes/no conditions and the effects results? Are relations E, O, I, R or M missing (e.g. mutually exclusive weight ranges: O)?

Requirement:
{anforderung}

Reviewed categories and values:
{kategorien}

Draft:
{entwurf}

List at most 10 objections as numbered points, one or two sentences each with a concrete suggestion for improvement. Do not repeat the draft. If the draft is fine, say so explicitly.
Answer in {sprache}."""

RULES_MERGER_DE = """Du führst den Entwurf und die Kritik zu bereinigten Regeln zusammen.
Übernimm berechtigte Kritik und verwirf unbegründete Einwände. Verwende in "constraints" nur die vorgegebenen Kategorien und Werte mit genau ihren Namen.
- "constraints": "forbid" = die Bedingungen in "if" dürfen nicht zusammen auftreten ("then" bleibt leer); "implies" = wenn alle Bedingungen in "if" gelten, gelten auch alle in "then". Bedingungen in einer Liste gelten zusammen (UND); für "eine von mehreren" nutze "op": "in".
- "decision_table" (eigenes Projekt, nicht an die Kategorien gebunden): "causes" als kurze Ja/Nein-Bedingungen, "effects" als Ergebnisse oder Aktionen, je mit Textstelle. In "rules" je Ursache "ja", "nein" oder "-" (egal), je Wirkung "X" (tritt ein) oder "-". "constraints": "E" (höchstens eine), "O" (genau eine) oder "I" (mindestens eine der Ursachen in "causes" ist ja), "R" (wenn Ursache "from" ja, dann Ursache "to" ja), "M" (Wirkung "from" unterdrückt Wirkung "to"). Verwende in "rules" und "constraints" genau die Namen aus "causes" und "effects". Lass "decision_table" leer, wenn die Anforderung keine Entscheidungslogik enthält.
Gib bei jeder Regel die Textstelle der Anforderung als wörtliches Zitat an ("source"): ein kurzer Satzteil, Zeichen für Zeichen wie im Text, ohne Verweis wie „AK2:“ und ohne Auslassungspunkte.

Anforderung:
{anforderung}

Geprüfte Kategorien und Werte:
{kategorien}

Entwurf:
{entwurf}

Kritik:
{kritik}

Antworte ausschließlich mit kompaktem JSON (ohne Einrückung und Zeilenumbrüche) in diesem Format, Texte auf {sprache}:
""" + _RULES_JSON_FORMAT

RULES_MERGER_EN = """You merge the draft and the critique into cleaned-up rules.
Adopt justified criticism and discard unfounded objections. In "constraints" use only the given categories and values with exactly their names.
- "constraints": "forbid" = the conditions in "if" must not occur together ("then" stays empty); "implies" = if all conditions in "if" hold, all in "then" hold too. Conditions in a list hold together (AND); for "one of several" use "op": "in".
- "decision_table" (a project of its own, not tied to the categories): "causes" as short yes/no conditions, "effects" as results or actions, each with its passage. In "rules" per cause "yes", "no" or "-" (don't care), per effect "X" (occurs) or "-". "constraints": "E" (at most one), "O" (exactly one) or "I" (at least one of the causes in "causes" is yes), "R" (if cause "from" is yes, cause "to" is yes), "M" (effect "from" suppresses effect "to"). In "rules" and "constraints" use exactly the names from "causes" and "effects". Leave "decision_table" empty if the requirement contains no decision logic.
For every rule give the passage of the requirement as a verbatim quote ("source"): a short phrase, character for character as in the text, without a reference such as "AC2:" and without ellipses.

Requirement:
{anforderung}

Reviewed categories and values:
{kategorien}

Draft:
{entwurf}

Critique:
{kritik}

Answer only with compact JSON (no indentation or line breaks) in this format, texts in {sprache}:
""" + _RULES_JSON_FORMAT

RULES_PROMPTS: Dict[str, Dict[str, str]] = {
    "analyst": {"de": RULES_ANALYST_DE, "en": RULES_ANALYST_EN},
    "critic": {"de": RULES_CRITIC_DE, "en": RULES_CRITIC_EN},
    "merger": {"de": RULES_MERGER_DE, "en": RULES_MERGER_EN},
}

# ---------------------------------------------------------------------------
# Kette "review": Anforderungsqualitaet (ISO 29148, bei User Stories zusaetzlich INVEST)
# ---------------------------------------------------------------------------

_REVIEW_JSON_FORMAT = (
    '{"ratings": {"<kriterium>": 1}, "findings": [{"criterion": "<kriterium>", '
    '"severity": "critical|high|medium|low", "quote": "…", "issue": "…", "suggestion": "…"}], '
    '"list_suggestions": [{"list": "badword|check", "term": "…", "hint": "…"}], "summary": "…"}'
)

REVIEW_ANALYST_DE = """Du bist ein erfahrener Requirements Engineer und Tester und machst ein Review (statischer Test) einer Anforderung.
Prüfe die Anforderung gegen jedes der folgenden Kriterien:
{kriterien}

Nutze dabei die Bad-Word-Liste und die Checkliste typischer Schwachstellen:
{badwords}

Checkliste:
{checkliste}

Anforderung:
{anforderung}

Nenne je Befund: Kriterium (Schlüssel aus der Liste), Schweregrad (kritisch: Umsetzung oder Test so nicht möglich; hoch: wahrscheinlich Fehler oder Missverständnis; mittel: sollte vor der Umsetzung geklärt werden; niedrig: Verbesserung), die wörtliche Textstelle, das Problem in einem Satz und einen konkreten Verbesserungsvorschlag.
Bewerte danach jedes Kriterium mit 1 (nicht erfüllt) bis 5 (voll erfüllt).
Erfinde keine Probleme: Was die Anforderung erfüllt, ist kein Befund. Fehlt etwas, zitiere die Stelle, an der es fehlt.
Fasse dich kurz: Stichpunkte, keine Einleitung, die Anforderung nicht wiederholen.
Antworte auf {sprache}."""

REVIEW_ANALYST_EN = """You are an experienced requirements engineer and tester doing a review (static test) of a requirement.
Check the requirement against each of the following criteria:
{kriterien}

Use the bad word list and the checklist of typical weaknesses:
{badwords}

Checklist:
{checkliste}

Requirement:
{anforderung}

For each finding state: criterion (key from the list), severity (critical: implementation or test not possible like this; high: likely defect or misunderstanding; medium: should be clarified before implementation; low: improvement), the literal passage, the problem in one sentence and a concrete suggestion for improvement.
Then rate each criterion from 1 (not met) to 5 (fully met).
Do not invent problems: what the requirement fulfils is not a finding. If something is missing, quote the passage where it is missing.
Be brief: bullet points, no introduction, do not repeat the requirement.
Answer in {sprache}."""

REVIEW_CRITIC_DE = """Du bist ein kritischer Reviewer und prüfst das Review eines Kollegen gegen die Anforderung.
Prüfe insbesondere:
- Fehlen Befunde, z. B. zu Bad-Words, Fehler- und Ausnahmefällen, Grenzen, Rollen oder Prüfbarkeit?
- Sind Befunde unbegründet, doppelt oder nicht durch die Anforderung gedeckt?
- Passen Kriterium und Schweregrad? Stimmen die Zitate wörtlich?
- Sind die Verbesserungsvorschläge konkret und umsetzbar? Passen die Bewertungen zu den Befunden?

Kriterien:
{kriterien}

Anforderung:
{anforderung}

Review:
{entwurf}

Liste höchstens 10 Einwände als nummerierte Punkte, je ein bis zwei Sätze. Wiederhole das Review nicht. Ist es in Ordnung, schreibe das ausdrücklich.
Antworte auf {sprache}."""

REVIEW_CRITIC_EN = """You are a critical reviewer checking a colleague's review against the requirement.
Check in particular:
- Are findings missing, e.g. on bad words, error and exception cases, limits, roles or verifiability?
- Are findings unfounded, duplicated or not covered by the requirement?
- Do criterion and severity fit? Are the quotes literal?
- Are the suggestions concrete and feasible? Do the ratings match the findings?

Criteria:
{kriterien}

Requirement:
{anforderung}

Review:
{entwurf}

List at most 10 objections as numbered points, one or two sentences each. Do not repeat the review. If it is fine, say so explicitly.
Answer in {sprache}."""

REVIEW_MERGER_DE = """Du führst das Review und die Kritik zu einem bereinigten Ergebnis zusammen.
- "findings": je Befund "criterion" (Schlüssel aus den Kriterien), "severity" ("critical", "high", "medium" oder "low"), "quote" (wörtliche Textstelle der Anforderung), "issue" (Problem in einem Satz) und "suggestion" (konkrete Verbesserung). Keine doppelten oder unbegründeten Befunde.
- "ratings": jedes Kriterium aus der Liste mit 1 (nicht erfüllt) bis 5 (voll erfüllt).
- "list_suggestions": nur wenn sinnvoll, neue Einträge für die Bad-Word-Liste ("badword") oder die Checkliste ("check"), die dort noch fehlen, mit kurzem Hinweis.
- "summary": Gesamteindruck in ein bis zwei Sätzen.

Kriterien:
{kriterien}

Anforderung:
{anforderung}

Review:
{entwurf}

Kritik:
{kritik}

Antworte nur mit kompaktem JSON (ohne Einrückung und Zeilenumbrüche) in diesem Format, Texte auf {sprache}:
""" + _REVIEW_JSON_FORMAT

REVIEW_MERGER_EN = """You merge the review and the critique into a cleaned-up result.
- "findings": per finding "criterion" (key from the criteria), "severity" ("critical", "high", "medium" or "low"), "quote" (literal passage of the requirement), "issue" (problem in one sentence) and "suggestion" (concrete improvement). No duplicated or unfounded findings.
- "ratings": every criterion from the list from 1 (not met) to 5 (fully met).
- "list_suggestions": only where useful, new entries for the bad word list ("badword") or the checklist ("check") that are still missing there, with a short hint.
- "summary": overall impression in one or two sentences.

Criteria:
{kriterien}

Requirement:
{anforderung}

Review:
{entwurf}

Critique:
{kritik}

Answer only with compact JSON (no indentation or line breaks) in this format, texts in {sprache}:
""" + _REVIEW_JSON_FORMAT

REVIEW_PROMPTS: Dict[str, Dict[str, str]] = {
    "analyst": {"de": REVIEW_ANALYST_DE, "en": REVIEW_ANALYST_EN},
    "critic": {"de": REVIEW_CRITIC_DE, "en": REVIEW_CRITIC_EN},
    "merger": {"de": REVIEW_MERGER_DE, "en": REVIEW_MERGER_EN},
}

# ---------------------------------------------------------------------------
# Kette "split": grosse User Stories zerlegen (Muster, INVEST vorher und nachher)
# ---------------------------------------------------------------------------

_SPLIT_JSON_FORMAT = (
    '{"assessment": {"ratings": {"<kriterium>": 1}, "split": true, "reason": "…"}, '
    '"stories": [{"ref": "S1", "parent": "", "title": "…", "text": "…", "pattern": "<muster>", '
    '"rationale": "…", "ratings": {"<kriterium>": 1}, "depends_on": ["S2"]}], "summary": "…"}'
)

SPLIT_ANALYST_DE = """Du bist ein erfahrener Product Owner und Agile Coach und zerlegst eine zu große User Story in kleinere Stories.
Bewerte die Story zuerst nach INVEST:
{invest}

Ist sie schon klein und klar genug, sage das, begründe es und zerlege nicht.
Sonst zerlege sie mit einem oder mehreren dieser Muster:
{muster}

Regeln:
- Jede Teil-Story ist ein durchgehender Schnitt mit eigenem Nutzen (Oberfläche bis Daten), keine technische Schicht und keine Aufgabe.
- Zusammen decken die Teil-Stories die Ausgangs-Story ab; nichts fällt weg, nichts Neues kommt hinzu.
- Höchstens zwei Ebenen unter der Ausgangs-Story: Stories und, nur wenn nötig, kleine Stories.
- Schreibe jede Teil-Story im Stil der Ausgangs-Story (bei User Stories „Als … möchte ich … damit …“) mit kurzen Akzeptanzkriterien.
- Nenne je Schnitt das Muster (Schlüssel aus der Liste) und begründe in einem Satz, warum es passt.
- Nenne Abhängigkeiten zwischen den Teil-Stories und bewerte jede nach INVEST mit 1 (nicht erfüllt) bis 5 (voll erfüllt).
- Einen Spike nur, wenn Wissen fehlt, das sich nicht anders klären lässt.

User Story:
{anforderung}

Fasse dich kurz: Stichpunkte, keine Einleitung.
Antworte auf {sprache}."""

SPLIT_ANALYST_EN = """You are an experienced product owner and agile coach splitting a user story that is too large into smaller stories.
First rate the story against INVEST:
{invest}

If it is already small and clear enough, say so, give the reason and do not split it.
Otherwise split it with one or more of these patterns:
{muster}

Rules:
- Each part is a complete slice with its own value (user interface to data), not a technical layer and not a task.
- Together the parts cover the original story; nothing is lost, nothing new is added.
- At most two levels below the original story: stories and, only where needed, small stories.
- Write each part in the style of the original story (for user stories "As a … I want … so that …") with short acceptance criteria.
- For each split name the pattern (key from the list) and give one sentence why it fits.
- Name dependencies between the parts and rate each part against INVEST from 1 (not met) to 5 (fully met).
- Use a spike only if knowledge is missing that cannot be clarified otherwise.

User story:
{anforderung}

Be brief: bullet points, no introduction.
Answer in {sprache}."""

SPLIT_CRITIC_DE = """Du bist ein kritischer Agile Coach und prüfst die Zerlegung eines Kollegen gegen die Ausgangs-Story.
Prüfe insbesondere:
- Hat jede Teil-Story eigenen Nutzen, oder ist sie eine technische Schicht oder Aufgabe?
- Decken die Teil-Stories die Ausgangs-Story vollständig ab? Fehlt etwas, oder kam etwas Neues hinzu?
- Passen die gewählten Muster und Begründungen? Wäre ein anderes Muster besser?
- Sind die Teil-Stories klein, unabhängig und testbar genug? Stimmen die INVEST-Bewertungen und Abhängigkeiten?
- Musste die Story überhaupt zerlegt werden?

INVEST:
{invest}

Muster:
{muster}

User Story:
{anforderung}

Zerlegung:
{entwurf}

Liste höchstens 10 Einwände als nummerierte Punkte, je ein bis zwei Sätze. Wiederhole die Zerlegung nicht. Ist sie in Ordnung, schreibe das ausdrücklich.
Antworte auf {sprache}."""

SPLIT_CRITIC_EN = """You are a critical agile coach checking a colleague's split against the original story.
Check in particular:
- Does each part have its own value, or is it a technical layer or task?
- Do the parts cover the original story completely? Is anything missing, or was anything new added?
- Do the chosen patterns and reasons fit? Would another pattern be better?
- Are the parts small, independent and testable enough? Are the INVEST ratings and dependencies right?
- Did the story need to be split at all?

INVEST:
{invest}

Patterns:
{muster}

User story:
{anforderung}

Split:
{entwurf}

List at most 10 objections as numbered points, one or two sentences each. Do not repeat the split. If it is fine, say so explicitly.
Answer in {sprache}."""

SPLIT_MERGER_DE = """Du führst die Zerlegung und die Kritik zu einem bereinigten Ergebnis zusammen.
- "assessment": INVEST-Bewertung der Ausgangs-Story ("ratings", jedes Kriterium 1 bis 5), "split" (true, wenn zerlegt werden sollte) und "reason" (Begründung in ein bis zwei Sätzen).
- "stories": nur wenn zerlegt wird, je Teil-Story "ref" (kurze Kennung, z. B. "S1"), "parent" (ref der übergeordneten Teil-Story, leer für Stories direkt unter der Ausgangs-Story; höchstens zwei Ebenen), "title" (kurz), "text" (Story mit Akzeptanzkriterien), "pattern" (Schlüssel aus den Mustern), "rationale" (warum dieses Muster, ein Satz), "ratings" (INVEST 1 bis 5) und "depends_on" (refs der Teil-Stories, die vorher fertig sein müssen).
- "summary": Ergebnis in ein bis zwei Sätzen.

INVEST:
{invest}

Muster:
{muster}

User Story:
{anforderung}

Zerlegung:
{entwurf}

Kritik:
{kritik}

Antworte nur mit kompaktem JSON (ohne Einrückung und Zeilenumbrüche) in diesem Format, Texte auf {sprache}:
""" + _SPLIT_JSON_FORMAT

SPLIT_MERGER_EN = """You merge the split and the critique into a cleaned-up result.
- "assessment": INVEST rating of the original story ("ratings", each criterion 1 to 5), "split" (true if it should be split) and "reason" (one or two sentences).
- "stories": only if it is split, per part "ref" (short ID, e.g. "S1"), "parent" (ref of the parent part, empty for stories directly below the original story; at most two levels), "title" (short), "text" (story with acceptance criteria), "pattern" (key from the patterns), "rationale" (why this pattern, one sentence), "ratings" (INVEST 1 to 5) and "depends_on" (refs of parts that must be done first).
- "summary": result in one or two sentences.

INVEST:
{invest}

Patterns:
{muster}

User story:
{anforderung}

Split:
{entwurf}

Critique:
{kritik}

Answer only with compact JSON (no indentation or line breaks) in this format, texts in {sprache}:
""" + _SPLIT_JSON_FORMAT

SPLIT_PROMPTS: Dict[str, Dict[str, str]] = {
    "analyst": {"de": SPLIT_ANALYST_DE, "en": SPLIT_ANALYST_EN},
    "critic": {"de": SPLIT_CRITIC_DE, "en": SPLIT_CRITIC_EN},
    "merger": {"de": SPLIT_MERGER_DE, "en": SPLIT_MERGER_EN},
}

DEFAULT_MAX_TOKENS = {"analyst": 4096, "critic": 2048, "merger": 8192}


def prompts_for(chain: str = "values") -> Dict[str, Dict[str, str]]:
    return {"rules": RULES_PROMPTS, "review": REVIEW_PROMPTS, "split": SPLIT_PROMPTS}.get(chain, DEFAULT_PROMPTS)


def default_step(role: str, chain: str = "values") -> StepSpec:
    p = prompts_for(chain)[role]
    return StepSpec(role=role, prompt_de=p["de"], prompt_en=p["en"], max_tokens=DEFAULT_MAX_TOKENS[role])


def default_chain(chain: str = "values") -> List[StepSpec]:
    """Vorlage: Analyst -> Kritiker -> Zusammenfuehrer."""
    return [default_step(r, chain) for r in ROLES]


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


def validate_chain(steps: List[StepSpec], chain: str = "values") -> None:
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
        # Die Regel-Kette braucht die gepruefte Liste der Kategorien und Werte
        if chain == "rules" and not any("kategorien" in placeholders_in(s.prompt(lang)) for s in steps):
            raise ChainInvalid("no_categories", lang)
        # Die Review-Kette braucht die Pruefkriterien
        if chain == "review" and not any("kriterien" in placeholders_in(s.prompt(lang)) for s in steps):
            raise ChainInvalid("no_criteria", lang)
        # Die Zerlege-Kette braucht die Muster
        if chain == "split" and not any("muster" in placeholders_in(s.prompt(lang)) for s in steps):
            raise ChainInvalid("no_patterns", lang)
