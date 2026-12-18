"""KI-Analyselauf: Agenten-Kette im Hintergrund ausfuehren und das Ergebnis als pruefbare Vorschlaege speichern.

- Der Lauf startet sofort mit Status ``running``; die Kette laeuft in einem eigenen Thread mit eigener
  Datenbank-Sitzung. Nach jedem Schritt wird der Dialog gespeichert (Fortschritt in der Oberflaeche).
- Lauf ``values``: je Kategorie, Wert und Unterklasse ein Vorschlag (``AiSuggestion``) mit Belegstelle.
  Werte gehoeren zu einer von zwei Gruppen: Aequivalenzklassen (``ec``, fachliche Kombinationen, Grundlage
  der Regeln) und Grenzwerte (``boundary``, Pruefung der Wertebereiche); beide werden getrennt uebernommen.
  Die Fundstelle des Zitats im analysierten Text wird gesucht; fehlt sie, ist das ein Hinweis auf eine
  erfundene Angabe.
- Lauf ``rules``: baut auf den angenommenen Kategorien/Werten eines ``values``-Laufs auf und liefert
  Constraints sowie Ursachen, Wirkungen und Regelzeilen einer Entscheidungstabelle. Namen, die nicht zu
  den geprueften Kategorien/Werten passen, werden als Problem am Vorschlag vermerkt.
- Laeuft ein Lauf nach einem Neustart nicht mehr (Thread weg), gilt er als abgebrochen (``interrupted``).
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models.ai import AiProvider, AiRun, AiSuggestion
from ..models.auth import User
from . import chain as ai_chain
from .prompts import ChainInvalid

VALUE_KINDS = ("valid", "invalid", "boundary")
VALUE_GROUPS = ("ec", "boundary")
CONSTRAINT_KINDS = ("forbid", "implies")
ATOM_OPS = ("eq", "ne", "in", "not_in")
DT_ROLES = ("cause", "effect")
NAME_MAX = 300
MAX_CATEGORIES = 100
MAX_VALUES = 100
MAX_CHILDREN = 30
MAX_CONSTRAINTS = 100
MAX_ATOMS = 20
MAX_DT_RULES = 200
DONT_CARE = "-"

KIND_LABELS = {"de": {"valid": "gültig", "invalid": "ungültig", "boundary": "Grenzwert"},
               "en": {"valid": "valid", "invalid": "invalid", "boundary": "boundary"}}

_active: Set[int] = set()
_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Belegstellen
# ---------------------------------------------------------------------------

_QUOTE_CHARS = "\"'„“”«»‚‘’"
_SKIP_CHARS = set("*_`#|>") | set(_QUOTE_CHARS)          # Markdown-Zeichen und Anfuehrungszeichen
_FOLD = {"×": "x", "–": "-", "—": "-", "\u00a0": " "}
_PREFIX_RE = re.compile(r"^\s*[^:\n]{1,40}:\s+")          # Verweis wie "AK2:" oder "Beispiel:" vor dem Zitat
# Auslassungen und Trenner (Tabellenzellen "Fall: Wert"). Kein \s* am Anfang: bei vielen Leerzeichen wuerde die
# Suche sehr langsam; Leerraum am Rand der Teile entfernt _fragments
_ELLIPSIS_RE = re.compile(r"(?:\.{3,}|…|[:;]\s)\s*")
_INNER_QUOTE_RE = re.compile(r"['„“\"‚‘]([^'„“”\"‚‘’]{3,})['“”\"‘’]")   # zitierte Stellen in einem Verweis
_FRAGMENT_MIN = 3
_COVERAGE = 0.6


def _normalize(text: str) -> Tuple[str, List[int]]:
    """Text fuer den Vergleich: ohne Markdown-Zeichen und Anfuehrungszeichen, klein, Leerraum einfach.

    Liefert zusaetzlich je Zeichen die Position im Original."""
    out: List[str] = []
    pos: List[int] = []
    space = True
    for i, ch in enumerate(text):
        if ch in _SKIP_CHARS:
            continue
        ch = _FOLD.get(ch, ch)
        if ch.isspace():
            if space:
                continue
            out.append(" ")
            pos.append(i)
            space = True
            continue
        out.append(ch.lower())
        pos.append(i)
        space = False
    return "".join(out), pos


def _fragments(norm: str, pos: List[int], quote: str) -> Optional[Tuple[int, int]]:
    """Zitat in Teilen (getrennt an Auslassungen) suchen; genug Teile muessen in Reihenfolge vorkommen."""
    parts = [f for f in (_normalize(x)[0].strip(" .,;:!?") for x in _ELLIPSIS_RE.split(quote)) if len(f) >= _FRAGMENT_MIN]
    if not parts:
        return None
    hits: List[Tuple[int, int]] = []
    at = 0
    for f in parts:
        i = norm.find(f, at)
        if i < 0:
            continue
        hits.append((i, i + len(f)))
        at = i + len(f)
    if not hits or sum(e - s for s, e in hits) < _COVERAGE * sum(len(f) for f in parts):
        return None
    return pos[hits[0][0]], pos[hits[-1][1] - 1] + 1


def locate(text: str, quote: Optional[str]) -> Optional[Tuple[int, int]]:
    """Fundstelle eines Zitats im Text.

    Reihenfolge: genau, ohne Gross/Klein, mit beliebigem Leerraum; dann tolerant gegen Markdown-Zeichen
    (``**``, ``|``, ``#``), Anfuehrungszeichen, einen vorangestellten Verweis ("AK2: …") und Auslassungen
    ("…", "..."), solange der groesste Teil des Zitats woertlich im Text steht."""
    if not quote or not text:
        return None
    q = quote.strip().strip(_QUOTE_CHARS).strip()
    if len(q) < 2:
        return None
    i = text.find(q)
    if i >= 0:
        return i, i + len(q)
    i = text.lower().find(q.lower())
    if i >= 0:
        return i, i + len(q)
    words = q.split()
    if not words:
        return None
    m = re.search(r"\s+".join(re.escape(w) for w in words), text, re.IGNORECASE)
    if m:
        return m.start(), m.end()
    norm, pos = _normalize(text)
    candidates = [q]
    prefix = _PREFIX_RE.match(q)
    if prefix and q[prefix.end():].strip():
        candidates.append(q[prefix.end():])
    candidates += _INNER_QUOTE_RE.findall(quote)   # z. B. "AK7, Beispiel 'Hoechstgewicht ueberschritten'"
    for cand in candidates:
        hit = _fragments(norm, pos, cand)
        if hit:
            return hit
    return None


# ---------------------------------------------------------------------------
# Ergebnis (values) -> Vorschlaege
# ---------------------------------------------------------------------------

def _s(v: Any, limit: int = NAME_MAX) -> str:
    if v is None:
        return ""
    if not isinstance(v, str):
        v = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
    v = " ".join(v.split())
    return v[:limit]


def _kind(v: Any) -> str:
    k = _s(v, 30).lower()
    aliases = {"gültig": "valid", "gueltig": "valid", "ungültig": "invalid", "ungueltig": "invalid",
               "error": "invalid", "fehler": "invalid", "grenzwert": "boundary", "boundary value": "boundary"}
    k = aliases.get(k, k)
    return k if k in VALUE_KINDS else "valid"


def _questions(run: AiRun, result: Any) -> None:
    questions = result.get("questions") if isinstance(result, dict) else None
    if not isinstance(questions, list):
        questions = []
    run.questions_json = json.dumps([_s(q, 1000) for q in questions if _s(q)][:50], ensure_ascii=False)


def _add(db: Session, run: AiRun, **fields: Any) -> AiSuggestion:
    quote = fields.pop("quote", None)
    loc = locate(run.input_text, quote)
    if loc is None and quote and fields.get("kind") == "value":
        loc = locate(run.input_text, fields.get("name"))   # Zitat ungenau, aber der Wert steht im Text
    x = AiSuggestion(run_id=run.id, source_quote=quote, quote_start=loc and loc[0], quote_end=loc and loc[1],
                     **fields)
    db.add(x)
    db.flush()
    return x


def group_of(s: AiSuggestion) -> str:
    """Gruppe eines Werts; alte Laeufe kennen nur value_kind "boundary"."""
    if s.value_group in VALUE_GROUPS:
        return s.value_group
    return "boundary" if s.value_kind == "boundary" else "ec"


def _boundary_kind(v: Any) -> str:
    k = _s(v, 30).lower()
    aliases = {"inside": "valid", "innerhalb": "valid", "in": "valid", "outside": "invalid",
               "außerhalb": "invalid", "ausserhalb": "invalid", "out": "invalid"}
    k = aliases.get(k, _kind(k))
    return "invalid" if k == "invalid" else "valid"


def _value_entry(v: Any) -> Tuple[str, str, Optional[str], list]:
    if isinstance(v, dict):
        children = v.get("children") if isinstance(v.get("children"), list) else []
        return _s(v.get("value")), _kind(v.get("kind")), _s(v.get("source"), 2000) or None, children
    return _s(v), "valid", None, []


def store_result(db: Session, run: AiRun, result: Any) -> int:
    """Kategorien, Werte und Unterklassen aus dem JSON der KI als Vorschlaege anlegen; liefert deren Zahl."""
    cats = result.get("categories") if isinstance(result, dict) else None
    _questions(run, result)
    count = 0
    seen_cats: Dict[str, AiSuggestion] = {}
    seen_values: Dict[int, List[Tuple[str, str]]] = {}   # je Kategorie (Gruppe, Wert), in Reihenfolge
    for c in (cats if isinstance(cats, list) else [])[:MAX_CATEGORIES]:
        if not isinstance(c, dict):
            continue
        name = _s(c.get("name"))
        if not name:
            continue
        key = name.lower()
        cat = seen_cats.get(key)
        if cat is None:   # gleichnamige Kategorien der KI zusammenfuehren
            cat = _add(db, run, kind="category", position=len(seen_cats), name=name,
                       quote=_s(c.get("source"), 2000) or None)
            seen_cats[key] = cat
            seen_values[cat.id] = []
            count += 1
        existing = seen_values[cat.id]
        values = c.get("values") if isinstance(c.get("values"), list) else []
        bounds = c.get("boundaries") if isinstance(c.get("boundaries"), list) else []
        entries = [(v, False) for v in values[:MAX_VALUES]] + [(b, True) for b in bounds[:MAX_VALUES]]
        for v, is_bound in entries:
            val, kind, quote, children = _value_entry(v)
            if is_bound:
                kind, children = _boundary_kind(v.get("kind") if isinstance(v, dict) else None), []
            group = "boundary" if is_bound or kind == "boundary" else "ec"
            if kind == "boundary":   # Grenzwert unter den Werten (altes Format): gueltiger Grenzwert
                kind, children = "valid", []
            if not val or (group, val.lower()) in existing:
                continue
            existing.append((group, val.lower()))
            value = _add(db, run, parent_id=cat.id, kind="value", position=len(existing) - 1, name=val,
                         value_kind=kind, value_group=group, quote=quote)
            count += 1
            seen_children: List[str] = []
            for ch in children[:MAX_CHILDREN]:   # Unterklassen (Verfeinerung des Werts)
                cval, ckind, cquote, _ = _value_entry(ch)
                if not cval or cval.lower() in seen_children or cval.lower() == val.lower():
                    continue
                seen_children.append(cval.lower())
                _add(db, run, parent_id=value.id, kind="value", position=len(seen_children) - 1, name=cval,
                     value_kind="valid" if ckind == "boundary" else ckind, value_group="ec", quote=cquote)
                count += 1
    return count


# ---------------------------------------------------------------------------
# Gepruefte Kategorien/Werte als Grundlage der Regel-Kette
# ---------------------------------------------------------------------------

def accepted_catalog(db: Session, run: AiRun) -> List[dict]:
    """Angenommene Kategorien mit ihren angenommenen Aequivalenzklassen (und Unterklassen) eines values-Laufs.

    Grenzwerte gehoeren nicht dazu: Sie pruefen Wertebereiche, keine fachlichen Kombinationen.
    Ergebnis: [{"name": str, "values": [{"name": str, "kind": str, "children": [{"name", "kind"}]}]}];
    Kategorien ohne angenommenen Wert fehlen.
    """
    rows = (db.query(AiSuggestion).filter(AiSuggestion.run_id == run.id, AiSuggestion.status == "accepted")
            .order_by(AiSuggestion.position, AiSuggestion.id).all())
    by_parent: Dict[Optional[int], List[AiSuggestion]] = {}
    for x in rows:
        by_parent.setdefault(x.parent_id, []).append(x)
    out = []
    for cat in (x for x in by_parent.get(None, []) if x.kind == "category"):
        values = [{"name": v.name, "kind": v.value_kind or "valid",
                   "children": [{"name": c.name, "kind": c.value_kind or "valid"} for c in by_parent.get(v.id, [])]}
                  for v in by_parent.get(cat.id, []) if group_of(v) == "ec"]
        if values:
            out.append({"name": cat.name, "values": values})
    return out


def accepted_boundaries(db: Session, run: AiRun, category_id: Optional[int] = None) -> int:
    """Zahl der angenommenen Grenzwerte unter angenommenen Kategorien (wahlweise nur einer Kategorie)."""
    rows = db.query(AiSuggestion).filter(AiSuggestion.run_id == run.id, AiSuggestion.status == "accepted").all()
    cats = {x.id for x in rows if x.kind == "category" and (category_id is None or x.id == category_id)}
    return sum(1 for x in rows if x.kind == "value" and x.parent_id in cats and group_of(x) == "boundary")


def catalog_text(catalog: List[dict], language: str = "de") -> str:
    """Katalog fuer den Platzhalter {kategorien}: eine Zeile je Kategorie."""
    # Die Art steht vor den Werten, nicht als Zusatz am Namen: sonst uebernimmt die KI "Wert (gültig)" als
    # Wertenamen in die Constraints, und die Regel laesst sich bei der Uebernahme keinem Wert zuordnen.
    labels = KIND_LABELS.get(language, KIND_LABELS["de"])
    sub = "sub-classes" if language == "en" else "Unterklassen"
    lines = []
    for c in catalog:
        by_kind: Dict[str, List[str]] = {}
        for v in c["values"]:
            text = v["name"]
            if v["children"]:
                text += f" [{sub}: " + ", ".join(ch["name"] for ch in v["children"]) + "]"
            by_kind.setdefault(v["kind"], []).append(text)
        parts = [f"{labels.get(k, k)}: " + " | ".join(names) for k, names in by_kind.items()]
        lines.append(f"- {c['name']}: " + "; ".join(parts))
    return "\n".join(lines) or "-"


# Kein \s* am Anfang (Laufzeit, siehe _ELLIPSIS_RE); strip_kind_suffix entfernt den Leerraum davor
_KIND_SUFFIX = re.compile(r"[(\[](?:g(?:ü|ue)ltig|ung(?:ü|ue)ltig|valid|invalid|grenzwert|boundary)[)\]]\s*$",
                          re.IGNORECASE)


def strip_kind_suffix(name: str) -> str:
    """Wertename ohne angehaengte Art, z. B. "bis 2 kg (gültig)" -> "bis 2 kg"."""
    return _KIND_SUFFIX.sub("", name or "").strip()


Lookup = Dict[str, Tuple[str, Dict[str, str]]]


def _lookup(catalog: List[dict]) -> Lookup:
    """Kategorie (klein) -> (Name, {Wert klein -> Name}); Unterklassen zaehlen als Werte."""
    out: Lookup = {}
    for c in catalog:
        vals: Dict[str, str] = {}
        for v in c["values"]:
            vals[v["name"].lower()] = v["name"]
            for ch in v["children"]:
                vals.setdefault(ch["name"].lower(), ch["name"])
        out[c["name"].lower()] = (c["name"], vals)
    return out


# ---------------------------------------------------------------------------
# Ergebnis (rules) -> Vorschlaege
# ---------------------------------------------------------------------------

def _atom(raw: Any, lookup: Lookup, problems: List[str]) -> Optional[dict]:
    if not isinstance(raw, dict):
        return None
    cat_raw = _s(raw.get("category"))
    if not cat_raw:
        return None
    vals_raw = raw.get("values", raw.get("value"))
    if not isinstance(vals_raw, list):
        vals_raw = [vals_raw]
    values = [_s(v) for v in vals_raw if _s(v)]
    if not values:
        return None
    op = _s(raw.get("op"), 10).lower() or ("eq" if len(values) == 1 else "in")
    if op not in ATOM_OPS:
        op = "eq"
    if op in ("eq", "ne") and len(values) > 1:
        op = "in" if op == "eq" else "not_in"
    entry = lookup.get(cat_raw.lower())
    if entry is None:
        problems.append(f"unknown_category:{cat_raw}")
        return {"category": cat_raw, "op": op, "values": values}
    cat_name, vals = entry
    resolved = []
    for v in values:
        name = vals.get(v.lower()) or vals.get(strip_kind_suffix(v).lower())
        if name is None:
            problems.append(f"unknown_value:{cat_name}={v}")
            name = v
        resolved.append(name)
    return {"category": cat_name, "op": op, "values": resolved}


def _atoms(raw: Any, lookup: Lookup, problems: List[str]) -> List[dict]:
    items = raw if isinstance(raw, list) else ([raw] if isinstance(raw, dict) else [])
    return [a for a in (_atom(r, lookup, problems) for r in items[:MAX_ATOMS]) if a]


def _atom_text(a: dict) -> str:
    sym = {"eq": "=", "ne": "≠", "in": "∈", "not_in": "∉"}[a["op"]]
    vals = a["values"][0] if a["op"] in ("eq", "ne") else "{" + ", ".join(a["values"]) + "}"
    return f"{a['category']} {sym} {vals}"


def store_rules(db: Session, run: AiRun, result: Any, catalog: List[dict]) -> int:
    """Constraints und Entscheidungstabelle aus dem JSON der KI als Vorschlaege anlegen."""
    _questions(run, result)
    if not isinstance(result, dict):
        return 0
    lookup = _lookup(catalog)
    count = 0
    constraints = result.get("constraints") if isinstance(result.get("constraints"), list) else []
    for c in constraints[:MAX_CONSTRAINTS]:
        if not isinstance(c, dict):
            continue
        problems: List[str] = []
        kind = _s(c.get("kind"), 20).lower()
        kind = {"verbot": "forbid", "forbidden": "forbid", "exclude": "forbid", "dependency": "implies",
                "wenn-dann": "implies"}.get(kind, kind)
        if kind not in CONSTRAINT_KINDS:
            kind = "implies" if c.get("then") else "forbid"
        cond = _atoms(c.get("if"), lookup, problems)
        then = _atoms(c.get("then"), lookup, problems) if kind == "implies" else []
        if not cond or (kind == "implies" and not then):
            continue
        name = _s(c.get("name")) or " ∧ ".join(_atom_text(a) for a in cond)
        _add(db, run, kind="constraint", position=count, name=name[:NAME_MAX],
             data_json=json.dumps({"kind": kind, "if": cond, "then": then}, ensure_ascii=False),
             problem=problems[0][:300] if problems else None, quote=_s(c.get("source"), 2000) or None)
        count += 1

    return count + store_decision_table(db, run, result.get("decision_table"))


YES = {"ja", "j", "yes", "y", "true", "wahr", "1", "x"}
NO = {"nein", "n", "no", "false", "falsch", "0"}
DT_CONSTRAINT_TYPES = ("E", "O", "I", "R", "M")


def _yes_no(v: Any) -> str:
    """Zelle einer Ursache: "ja", "nein" oder "-" (egal)."""
    if isinstance(v, bool):
        return "ja" if v else "nein"
    t = _s(v, 20).lower()
    return "ja" if t in YES else "nein" if t in NO else DONT_CARE


def _effect_cell(v: Any) -> str:
    """Zelle einer Wirkung: "X" (tritt ein) oder "-"."""
    if isinstance(v, bool):
        return "X" if v else DONT_CARE
    t = _s(v, 20).lower()
    return "X" if t in YES else DONT_CARE


def store_decision_table(db: Session, run: AiRun, dt: Any) -> int:
    """Entscheidungstabelle als eigenes Projekt: Ursachen sind Ja/Nein-Bedingungen, Wirkungen Ergebnisse,
    beide mit eigenen Namen (nicht an die Kategorien gebunden). Dazu Regelzeilen und Constraints E/O/I/R/M."""
    if not isinstance(dt, dict):
        return 0
    count = 0
    names: Dict[str, Tuple[str, str]] = {}          # casefold -> (Name, Rolle)
    for role, key in (("cause", "causes"), ("effect", "effects")):
        for raw in (dt.get(key) if isinstance(dt.get(key), list) else [])[:MAX_DT_RULES]:
            name = _s(raw.get("name") if isinstance(raw, dict) else raw)[:NAME_MAX]
            if not name or name.casefold() in names:
                continue
            names[name.casefold()] = (name, role)
            quote = _s(raw.get("source"), 2000) if isinstance(raw, dict) else ""
            _add(db, run, kind="dt_role", position=len(names) - 1, name=name,
                 data_json=json.dumps({"role": role}), quote=quote or None)
            count += 1

    def find(raw: Any, role: str) -> Optional[str]:
        hit = names.get(_s(raw).casefold())
        return hit[0] if hit and hit[1] == role else None

    n = 0
    for r in (dt.get("rules") if isinstance(dt.get("rules"), list) else [])[:MAX_DT_RULES]:
        if not isinstance(r, dict):
            continue
        problems: List[str] = []
        c_map: Dict[str, str] = {}
        e_map: Dict[str, str] = {}
        for part, role, cell, out in (("causes", "cause", _yes_no, c_map), ("effects", "effect", _effect_cell, e_map)):
            raw = r.get(part)
            for k, v in (raw.items() if isinstance(raw, dict) else []):
                name = find(k, role)
                if name is None:
                    problems.append(f"unknown_condition:{_s(k)}")
                    continue
                out[name] = cell(v)
        if not any(v != DONT_CARE for v in c_map.values()):
            continue
        n += 1
        _add(db, run, kind="dt_rule", position=n - 1, name=f"R{n}",
             data_json=json.dumps({"causes": c_map, "effects": e_map}, ensure_ascii=False),
             problem=problems[0][:300] if problems else None, quote=_s(r.get("source"), 2000) or None)
        count += 1

    m = 0
    for c in (dt.get("constraints") if isinstance(dt.get("constraints"), list) else [])[:MAX_CONSTRAINTS]:
        if not isinstance(c, dict):
            continue
        ctype = _s(c.get("type"), 5).upper()[:1]
        if ctype not in DT_CONSTRAINT_TYPES:
            continue
        if ctype in ("E", "O", "I"):
            raw = c.get("causes") if isinstance(c.get("causes"), list) else c.get("targets")
            targets = [x for x in dict.fromkeys(find(t, "cause") for t in (raw if isinstance(raw, list) else [])) if x]
            if len(targets) < 2:
                continue
            data = {"type": ctype, "targets": targets}
            label = f"{ctype}: " + " | ".join(targets)
        else:
            role = "effect" if ctype == "M" else "cause"
            a, b = find(c.get("from"), role), find(c.get("to"), role)
            if not a or not b or a == b:
                continue
            data = {"type": ctype, "from": a, "to": b}
            label = f"{ctype}: {a} → {b}"
        _add(db, run, kind="dt_constraint", position=m, name=label[:NAME_MAX],
             data_json=json.dumps(data, ensure_ascii=False), quote=_s(c.get("source"), 2000) or None)
        m += 1
        count += 1
    return count


# ---------------------------------------------------------------------------
# Ausfuehren
# ---------------------------------------------------------------------------

def _execute(run_id: int, user_id: int) -> None:
    db = SessionLocal()
    try:
        run = db.get(AiRun, run_id)
        user = db.get(User, user_id)
        provider = db.get(AiProvider, run.provider_id) if run and run.provider_id else None
        if run is None:
            return
        if user is None or provider is None:
            run.status, run.error_code, run.finished_at = "failed", "provider_not_allowed", _now()
            db.commit()
            return
        steps: List[dict] = []

        def on_step(sr: ai_chain.StepResult) -> None:
            steps.append({"index": sr.index, "role": sr.role, "name": sr.name, "provider_name": sr.provider_name,
                          "model": sr.model, "output": sr.output, "input_tokens": sr.input_tokens,
                          "output_tokens": sr.output_tokens, "truncated": sr.truncated, "seconds": sr.seconds,
                          "prompt_hash": sr.prompt_hash, "max_tokens": sr.max_tokens})
            run.steps_json = json.dumps(steps, ensure_ascii=False)
            run.step_started_at = None
            run.total_tokens = sum(s["input_tokens"] + s["output_tokens"] for s in steps)
            db.commit()

        def on_start(index: int, name: str) -> None:
            run.step_started_at = _now()
            db.commit()

        catalog: List[dict] = json.loads(run.context_json or "[]") if run.kind == "rules" else []
        try:
            result = ai_chain.run_chain(db, user, provider, run.input_text, run.language, purpose="analysis",
                                        on_step=on_step, on_start=on_start, chain=run.kind,
                                        categories=catalog_text(catalog, run.language) if catalog else "")
        except ChainInvalid:   # gespeicherte Kette verletzt eine Regel
            run.status, run.error_code, run.finished_at = "failed", "chain_invalid", _now()
            db.commit()
            return
        run.total_tokens = result.total_tokens
        if result.error:
            run.status, run.error_code, run.failed_step = "failed", result.error, result.failed_step
        else:
            if run.kind == "rules":
                store_rules(db, run, result.result, catalog)
            else:
                store_result(db, run, result.result)
            run.status = "done"
        run.finished_at = _now()
        db.commit()
    except Exception:  # unerwarteter Fehler: Lauf nicht "running" haengen lassen
        db.rollback()
        run = db.get(AiRun, run_id)
        if run is not None and run.status == "running":
            run.status, run.error_code, run.finished_at = "failed", "internal_error", _now()
            db.commit()
        raise
    finally:
        with _lock:
            _active.discard(run_id)
        db.close()


def _thread_spawn(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, name="ai-analysis-run", daemon=True).start()


# Fuer Tests ersetzbar (z. B. sofort im selben Thread ausfuehren)
spawn: Callable[[Callable[[], None]], None] = _thread_spawn


def start(run_id: int, user_id: int) -> None:
    with _lock:
        _active.add(run_id)
    spawn(lambda: _execute(run_id, user_id))


def is_active(run_id: int) -> bool:
    with _lock:
        return run_id in _active


def mark_interrupted(db: Session, run: AiRun) -> None:
    """Lauf steht auf "running", aber kein Thread arbeitet mehr daran (z. B. nach Neustart)."""
    if run.status == "running" and not is_active(run.id):
        run.status, run.error_code, run.finished_at = "failed", "interrupted", _now()
        db.commit()
