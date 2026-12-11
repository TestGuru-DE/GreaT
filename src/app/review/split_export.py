"""Story-Splitting: Export einer Zerlegung als Markdown, CSV (Jira) und JSON.

Exportiert werden die Ausgangs-Story mit Bewertung und die Teil-Stories eines Laufs, wahlweise nur
angenommene (Standard) oder alle. Eine angenommene kleine Story unter einer nicht angenommenen Story
rueckt dabei eine Ebene hoeher, damit nichts verloren geht.

CSV fuer den Jira-Import: Komma, UTF-8 mit BOM, Formelschutz. Die Ausgangs-Story ist ein Epic, Stories
und kleine Stories sind Stories; ``Issue Id`` und ``Parent Id`` bilden den Baum ab.
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..export_utils import escape_spreadsheet_value
from ..models.review import StorySplit, StorySplitNode, StorySplitRun
from . import criteria, splitting

T = {
    "de": {"story": "Ausgangs-Story", "assessment": "Bewertung", "split": "Empfehlung: zerlegen",
           "keep": "Empfehlung: nicht zerlegen", "invest_before": "INVEST vorher", "parts": "Teil-Stories",
           "pattern": "Muster", "rationale": "Begründung", "depends": "Hängt ab von", "invest": "INVEST",
           "status": "Status", "summary": "Zusammenfassung", "none": "(keine)",
           "states": {"open": "offen", "accepted": "angenommen", "rejected": "abgelehnt"}},
    "en": {"story": "Original story", "assessment": "Rating", "split": "Recommendation: split",
           "keep": "Recommendation: do not split", "invest_before": "INVEST before", "parts": "Parts",
           "pattern": "Pattern", "rationale": "Reason", "depends": "Depends on", "invest": "INVEST",
           "status": "Status", "summary": "Summary", "none": "(none)",
           "states": {"open": "open", "accepted": "accepted", "rejected": "rejected"}},
}


@dataclass
class Part:
    node: StorySplitNode
    children: List["Part"] = field(default_factory=list)


def _lang(language: Optional[str]) -> str:
    return language if language in T else "de"


def tree(nodes: List[StorySplitNode], only_accepted: bool = True) -> List[Part]:
    """Baum der Teil-Stories in Reihenfolge; bei ``only_accepted`` nur angenommene (Waisen ruecken hoch)."""
    by_parent: Dict[Optional[int], List[StorySplitNode]] = {}
    for n in nodes:
        by_parent.setdefault(n.parent_id, []).append(n)
    for xs in by_parent.values():
        xs.sort(key=lambda n: (n.position, n.id))
    out: List[Part] = []
    for top in by_parent.get(None, []):
        kids = [Part(c) for c in by_parent.get(top.id, []) if not only_accepted or c.status == "accepted"]
        if not only_accepted or top.status == "accepted":
            out.append(Part(top, kids))
        else:
            out.extend(kids)
    return out


def flat(parts: List[Part]):
    for p in parts:
        yield p, 1
        for c in p.children:
            yield c, 2


def _refs(n: StorySplitNode, ref_of: Dict[int, str]) -> List[str]:
    return [ref_of[i] for i in json.loads(n.depends_on_json or "[]") if i in ref_of]


def _invest(ratings: dict, lang: str) -> str:
    return ", ".join(f"{criteria.label(k, lang)} {ratings[k]}" for k in criteria.INVEST if k in ratings)


def markdown(split: StorySplit, run: StorySplitRun, nodes: List[StorySplitNode], only_accepted: bool = True) -> str:
    lang = _lang(run.language)
    t = T[lang]
    ref_of = {n.id: n.ref for n in nodes}
    ratings = json.loads(run.ratings_json or "{}")
    lines = [f"# {split.title}", "", f"## {t['story']}", "", run.input_text.strip(), ""]
    lines += [f"## {t['assessment']}", "", f"**{t['split'] if run.split_needed is not False else t['keep']}**", ""]
    if run.assessment:
        lines += [run.assessment.strip(), ""]
    if ratings:
        lines += [f"{t['invest_before']}: {_invest(ratings, lang)}", ""]
    lines += [f"## {t['parts']}", ""]
    parts = tree(nodes, only_accepted)
    if not parts:
        lines += [t["none"], ""]
    for p, level in flat(parts):
        n = p.node
        lines.append(f"{'###' if level == 1 else '####'} {n.ref} {n.title}")
        lines.append("")
        if n.text.strip():
            lines += [n.text.strip(), ""]
        meta = [f"- {t['pattern']}: {splitting.label(n.pattern, lang)}"]
        if n.rationale:
            meta.append(f"- {t['rationale']}: {n.rationale}")
        inv = _invest(json.loads(n.ratings_json or "{}"), lang)
        if inv:
            meta.append(f"- {t['invest']}: {inv}")
        deps = _refs(n, ref_of)
        if deps:
            meta.append(f"- {t['depends']}: {', '.join(deps)}")
        if not only_accepted:
            meta.append(f"- {t['status']}: {t['states'].get(n.status, n.status)}")
        lines += meta + [""]
    if run.summary:
        lines += [f"## {t['summary']}", "", run.summary.strip(), ""]
    return "\n".join(lines)


def csv_text(split: StorySplit, run: StorySplitRun, nodes: List[StorySplitNode], only_accepted: bool = True) -> bytes:
    """Jira-CSV: Epic fuer die Ausgangs-Story, Stories darunter (Issue Id / Parent Id)."""
    lang = _lang(run.language)
    t = T[lang]
    ref_of = {n.id: n.ref for n in nodes}
    out = io.StringIO(newline="")
    w = csv.writer(out, delimiter=",", lineterminator="\r\n")
    w.writerow(["Issue Id", "Parent Id", "Issue Type", "Summary", "Description", "Labels"])
    w.writerow([escape_spreadsheet_value(v) for v in ["E", "", "Epic", split.title, run.input_text.strip(), ""]])
    for p, level in flat(tree(nodes, only_accepted)):
        n = p.node
        parent = "E" if level == 1 or n.parent_id is None else ref_of.get(n.parent_id, "E")
        desc = [n.text.strip()]
        if n.rationale:
            desc.append(f"{t['rationale']}: {n.rationale}")
        deps = _refs(n, ref_of)
        if deps:
            desc.append(f"{t['depends']}: {', '.join(deps)}")
        label = "story-splitting-" + n.pattern.replace("_", "-")
        row = [n.ref, parent, "Story", n.title, "\n\n".join(x for x in desc if x), label]
        w.writerow([escape_spreadsheet_value(v) for v in row])
    return out.getvalue().encode("utf-8-sig")


def json_data(split: StorySplit, run: StorySplitRun, nodes: List[StorySplitNode], only_accepted: bool = True) -> dict:
    ref_of = {n.id: n.ref for n in nodes}

    def part(p: Part) -> dict:
        n = p.node
        return {"ref": n.ref, "title": n.title, "text": n.text, "pattern": n.pattern, "rationale": n.rationale,
                "ratings": json.loads(n.ratings_json or "{}"), "depends_on": _refs(n, ref_of), "status": n.status,
                "origin": n.origin, "children": [part(c) for c in p.children]}

    return {"title": split.title, "language": run.language, "story": run.input_text,
            "patterns": json.loads(run.patterns_json or "[]"),
            "assessment": {"split": run.split_needed, "reason": run.assessment,
                           "ratings": json.loads(run.ratings_json or "{}")},
            "summary": run.summary, "only_accepted": only_accepted,
            "stories": [part(p) for p in tree(nodes, only_accepted)]}
