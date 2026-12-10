"""Bericht eines Reviews als Markdown oder CSV.

Je Anforderung zaehlt der juengste abgeschlossene KI-Review-Lauf. In den Bericht gehen nur
angenommene Befunde (der Anforderungstext bleibt unveraendert); noch offene Befunde werden
gezaehlt, damit sichtbar ist, dass die Pruefung nicht abgeschlossen ist. Texte in der Sprache
des Reviews.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from ..export_utils import escape_spreadsheet_value
from ..models.review import Review, ReviewFinding, ReviewItem, ReviewListEntry, ReviewRun
from . import criteria
from . import lists as review_lists

SEVERITY_LABELS = {
    "de": {"critical": "kritisch", "high": "hoch", "medium": "mittel", "low": "niedrig"},
    "en": {"critical": "critical", "high": "high", "medium": "medium", "low": "low"},
}
TYPE_LABELS = {"de": {"requirement": "Anforderung", "user_story": "User Story"},
               "en": {"requirement": "Requirement", "user_story": "User story"}}
_SEVERITY_ORDER = {s: i for i, s in enumerate(criteria.SEVERITIES)}

T = {
    "de": {
        "title": "Review-Bericht", "created": "Erstellt", "language": "Sprache", "lang_name": "Deutsch",
        "items": "Anforderungen", "reviewed": "mit KI-Review", "accepted": "angenommene Befunde",
        "open_note": "Noch nicht geprüfte Befunde: {n} (nicht im Bericht).",
        "overview": "Übersicht", "id": "Kennung", "requirement": "Anforderung", "type": "Typ",
        "avg": "Ø Bewertung", "findings": "Befunde", "badwords": "Bad-Words",
        "not_reviewed": "Noch kein abgeschlossenes KI-Review.", "run": "KI-Review",
        "summary": "Gesamteindruck", "text": "Text", "ratings": "Bewertung (1 = nicht erfüllt, 5 = voll erfüllt)",
        "criterion": "Kriterium", "rating": "Bewertung", "found_badwords": "Gefundene Bad-Words",
        "accepted_findings": "Angenommene Befunde", "none": "keine", "quote": "Zitat",
        "suggestion": "Vorschlag", "reviewed_by": "Geprüft von", "reviewed_at": "Geprüft am",
        "severity": "Schweregrad", "issue": "Problem", "open_item": "Noch offene Befunde: {n}.",
        "invest_note": "ISO/IEC/IEEE 29148; User Stories zusätzlich INVEST.",
    },
    "en": {
        "title": "Review report", "created": "Created", "language": "Language", "lang_name": "English",
        "items": "requirements", "reviewed": "with AI review", "accepted": "accepted findings",
        "open_note": "Findings not yet reviewed: {n} (not in the report).",
        "overview": "Overview", "id": "ID", "requirement": "Requirement", "type": "Type",
        "avg": "Avg. rating", "findings": "Findings", "badwords": "Bad words",
        "not_reviewed": "No completed AI review yet.", "run": "AI review",
        "summary": "Overall impression", "text": "Text", "ratings": "Rating (1 = not met, 5 = fully met)",
        "criterion": "Criterion", "rating": "Rating", "found_badwords": "Bad words found",
        "accepted_findings": "Accepted findings", "none": "none", "quote": "Quote",
        "suggestion": "Suggestion", "reviewed_by": "Reviewed by", "reviewed_at": "Reviewed at",
        "severity": "Severity", "issue": "Problem", "open_item": "Findings still open: {n}.",
        "invest_note": "ISO/IEC/IEEE 29148; user stories additionally INVEST.",
    },
}


class ItemReport:
    def __init__(self, item: ReviewItem, run: Optional[ReviewRun], findings: List[ReviewFinding], badwords: List[str]):
        self.item, self.run, self.badwords = item, run, badwords
        self.accepted = sorted((f for f in findings if f.status == "accepted"),
                               key=lambda f: (_SEVERITY_ORDER.get(f.severity, 9), f.position, f.id))
        self.open = sum(1 for f in findings if f.status == "open")
        self.ratings: Dict[str, int] = json.loads(run.ratings_json or "{}") if run else {}

    @property
    def avg(self) -> Optional[float]:
        return round(sum(self.ratings.values()) / len(self.ratings), 1) if self.ratings else None

    @property
    def label(self) -> str:
        return f"{self.item.key} {self.item.title}".strip() if self.item.key else self.item.title


def collect(db: Session, review: Review) -> List[ItemReport]:
    items = (db.query(ReviewItem).filter(ReviewItem.review_id == review.id)
             .order_by(ReviewItem.position, ReviewItem.id).all())
    latest: Dict[int, ReviewRun] = {}
    for run in (db.query(ReviewRun).filter(ReviewRun.review_id == review.id, ReviewRun.status == "done")
                .order_by(ReviewRun.id.desc())):
        if run.item_id is not None and run.item_id not in latest:
            latest[run.item_id] = run
    run_ids = [r.id for r in latest.values()]
    by_run: Dict[int, List[ReviewFinding]] = {}
    if run_ids:
        for f in db.query(ReviewFinding).filter(ReviewFinding.run_id.in_(run_ids)):
            by_run.setdefault(f.run_id, []).append(f)
    entries = db.query(ReviewListEntry).filter(ReviewListEntry.kind == "badword",
                                               ReviewListEntry.language == review.language).all()
    out = []
    for x in items:
        run = latest.get(x.id)
        hits = []
        for h in review_lists.find_badwords(x.text, entries):
            if h.text.lower() not in (w.lower() for w in hits):
                hits.append(h.text)
        out.append(ItemReport(x, run, by_run.get(run.id, []) if run else [], hits))
    return out


def _lang(review: Review) -> str:
    return review.language if review.language in T else "de"


def _date(dt: Optional[datetime]) -> str:
    return dt.strftime("%Y-%m-%d %H:%M") if dt else ""


def _cell(text: object) -> str:
    """Wert fuer eine Markdown-Tabellenzelle: einzeilig, ohne Spaltentrenner."""
    return " ".join(str(text or "").split()).replace("|", "\\|")


def _num(value: Optional[float], lang: str) -> str:
    if value is None:
        return "–"
    s = f"{value:.1f}"
    return s.replace(".", ",") if lang == "de" else s


def markdown(db: Session, review: Review) -> str:
    lang = _lang(review)
    t, sev, types = T[lang], SEVERITY_LABELS[lang], TYPE_LABELS[lang]
    reports = collect(db, review)
    reviewed = [r for r in reports if r.run]
    accepted = sum(len(r.accepted) for r in reports)
    open_total = sum(r.open for r in reports)
    now = datetime.now(timezone.utc)

    lines = [f"# {t['title']}: {_cell(review.title)}", ""]
    if review.description:
        lines += [review.description.strip(), ""]
    lines.append(f"{t['created']}: {_date(now)} UTC · {t['language']}: {t['lang_name']} · "
                 f"{t['items'][:1].upper() + t['items'][1:]}: {len(reports)} · {t['reviewed'][:1].upper() + t['reviewed'][1:]}: "
                 f"{len(reviewed)} · {t['accepted'][:1].upper() + t['accepted'][1:]}: {accepted}")
    lines.append("")
    lines.append(t["invest_note"])
    if open_total:
        lines += ["", "> " + t["open_note"].format(n=open_total)]
    lines += ["", f"## {t['overview']}", "",
              f"| # | {t['requirement']} | {t['type']} | {t['avg']} | {t['findings']} | {t['badwords']} |",
              "|---|---|---|---|---|---|"]
    for i, r in enumerate(reports, 1):
        lines.append(f"| {i} | {_cell(r.label)} | {types.get(r.item.item_type, r.item.item_type)} | "
                     f"{_num(r.avg, lang)} | {len(r.accepted) if r.run else '–'} | {len(r.badwords)} |")

    for i, r in enumerate(reports, 1):
        lines += ["", f"## {i}. {_cell(r.label)}", "", f"{t['type']}: {types.get(r.item.item_type, r.item.item_type)}"]
        if r.item.source_name:
            lines[-1] += " · " + ", ".join(x for x in (r.item.source_name, r.item.source_ref) if x)
        lines += ["", "\n".join("> " + line if line.strip() else ">" for line in r.item.text.strip().splitlines()), ""]
        lines.append(f"{t['found_badwords']}: " + (", ".join(f"„{w}“" if lang == "de" else f'"{w}"' for w in r.badwords)
                                                  if r.badwords else t["none"]))
        if not r.run:
            lines += ["", f"*{t['not_reviewed']}*"]
            continue
        lines += ["", f"{t['run']}: {r.run.provider_name} · {r.run.model} · {_date(r.run.finished_at)}"]
        if r.run.summary:
            lines += ["", f"**{t['summary']}:** {r.run.summary}"]
        if r.ratings:
            lines += ["", f"**{t['ratings']}**", "", f"| {t['criterion']} | {t['rating']} |", "|---|---|"]
            for k in criteria.criteria_for(r.run.item_type):
                if k in r.ratings:
                    lines.append(f"| {criteria.label(k, lang)} | {r.ratings[k]} |")
        lines += ["", f"**{t['accepted_findings']}**", ""]
        if not r.accepted:
            lines.append(t["none"])
        for n, f in enumerate(r.accepted, 1):
            lines.append(f"{n}. **[{sev.get(f.severity, f.severity)}] {criteria.label(f.criterion, lang)}:** {f.issue}")
            if f.source_quote:
                q = f"„{f.source_quote}“" if lang == "de" else f'"{f.source_quote}"'
                lines.append(f"   - {t['quote']}: {q}")
            if f.suggestion:
                lines.append(f"   - {t['suggestion']}: {f.suggestion}")
            if f.reviewed_by_name:
                lines.append(f"   - {t['reviewed_by']}: {f.reviewed_by_name}, {_date(f.reviewed_at)}")
        if r.open:
            lines += ["", f"*{t['open_item'].format(n=r.open)}*"]
    return "\n".join(lines).rstrip() + "\n"


def csv_text(db: Session, review: Review) -> bytes:
    """Eine Zeile je angenommenem Befund (Semikolon, UTF-8 mit BOM, Formelschutz)."""
    lang = _lang(review)
    t, sev, types = T[lang], SEVERITY_LABELS[lang], TYPE_LABELS[lang]
    out = io.StringIO(newline="")
    w = csv.writer(out, delimiter=";", lineterminator="\r\n")
    w.writerow([t["id"], t["requirement"], t["type"], t["avg"], t["criterion"], t["severity"], t["issue"],
                t["suggestion"], t["quote"], t["reviewed_by"], t["reviewed_at"]])
    for r in collect(db, review):
        for f in r.accepted:
            row = [r.item.key or "", r.item.title, types.get(r.item.item_type, r.item.item_type), _num(r.avg, lang),
                   criteria.label(f.criterion, lang), sev.get(f.severity, f.severity), f.issue, f.suggestion or "",
                   f.source_quote or "", f.reviewed_by_name or "", _date(f.reviewed_at)]
            w.writerow([escape_spreadsheet_value(v) for v in row])
    return out.getvalue().encode("utf-8-sig")
