"""Agenten-Kette laden, speichern und ausfuehren.

Ablauf: Jeder Schritt bekommt seinen Prompt (in der Sprache der Analyse) mit ersetzten Platzhaltern.
- ``{anforderung}``  Anforderungstext
- ``{datenklassen}`` Katalog der Datenklassen (Pfad: Werte), gekuerzt
- ``{kategorien}``   gepruefte Kategorien und Werte (nur Kette "rules")
- ``{entwurf}``      letzter Entwurf (Ergebnis des letzten Analysten oder Zusammenfuehrers)
- ``{kritik}``       Kritik seit dem letzten Entwurf (alle Kritiker dazwischen)
- ``{verlauf}``      bisheriger Dialog aller Schritte
- ``{sprache}``      Sprache der Antwort (Deutsch/English)

Alle KI-Aufrufe laufen ueber ``service.call`` (Freigabe, Rechte, Token-Grenzen, Protokoll).
Die Token-Grenze je Analyse gilt fuer die ganze Kette.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from sqlalchemy.orm import Session

from ..models import DataNode
from ..models.ai import AiAgentStep, AiProvider
from ..models.auth import User
from . import service
from .prompts import LANGUAGE_NAMES, StepSpec, default_chain, render, validate_chain
from .providers import AiError, Message

DATENKLASSEN_MAX_CHARS = 6000
DATENKLASSEN_MAX_VALUES = 12
VALUE_MAX_CHARS = 60


# ---------------------------------------------------------------------------
# Kette laden / speichern
# ---------------------------------------------------------------------------

def load_chain(db: Session, chain: str = "values") -> tuple[List[StepSpec], bool]:
    """Gespeicherte Kette oder die Standard-Kette; zweiter Wert: ist es die Standard-Kette?"""
    rows = (db.query(AiAgentStep).filter(AiAgentStep.chain == chain)
            .order_by(AiAgentStep.position, AiAgentStep.id).all())
    if not rows:
        return default_chain(chain), True
    return [StepSpec(role=r.role, prompt_de=r.prompt_de, prompt_en=r.prompt_en, name=r.name or "",
                     provider_id=r.provider_id, max_tokens=r.max_tokens) for r in rows], False


def _digest(data: Any) -> str:
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def prompt_hash(template: str) -> str:
    """Kurzer Fingerabdruck einer Prompt-Vorlage (vor dem Einsetzen der Platzhalter)."""
    return _digest(template)


def chain_version(steps: List[StepSpec], is_default: bool, language: str,
                  temperatures: Optional[List[Optional[float]]] = None) -> str:
    """Fingerabdruck der Kette in der Sprache des Laufs: "standard:<hash>" oder "custom:<hash>".

    Erfasst Reihenfolge, Rolle, Name, Anbieter, Token-Grenze und Prompt je Schritt, dazu die
    Temperatur, mit der jeder Schritt laeuft (None = Standard des Anbieters). Gleiche Kette
    und gleiche Sprache ergeben denselben Wert; so laesst sich spaeter erkennen, ob ein Lauf mit
    der heutigen Kette wiederholbar ist.
    """
    language = language if language in LANGUAGE_NAMES else "de"
    data = [[s.role, s.name or "", s.provider_id, s.max_tokens, s.prompt(language)] for s in steps]
    if temperatures is not None:
        data = [row + [temperatures[i] if i < len(temperatures) else None] for i, row in enumerate(data)]
    return ("standard:" if is_default else "custom:") + _digest(data)


def fingerprint(db: Session, steps: List[StepSpec], is_default: bool, language: str,
                provider_id: Optional[int]) -> str:
    """Fingerabdruck der Kette inkl. der Temperatur, mit der jeder Schritt laeuft.

    Schritte ohne eigenen Anbieter laufen mit dem Anbieter des Laufs.
    """
    temps: List[Optional[float]] = []
    for s in steps:
        pid = s.provider_id or provider_id
        p = db.get(AiProvider, pid) if pid else None
        temps.append(p.temperature if p is not None else None)
    return chain_version(steps, is_default, language, temps)


def save_chain(db: Session, steps: List[StepSpec], chain: str = "values") -> None:
    validate_chain(steps, chain)
    db.query(AiAgentStep).filter(AiAgentStep.chain == chain).delete()
    for i, s in enumerate(steps):
        db.add(AiAgentStep(chain=chain, position=i, name=s.name, role=s.role, provider_id=s.provider_id,
                           max_tokens=s.max_tokens, prompt_de=s.prompt_de, prompt_en=s.prompt_en))
    db.commit()


def reset_chain(db: Session, chain: str = "values") -> None:
    db.query(AiAgentStep).filter(AiAgentStep.chain == chain).delete()
    db.commit()


# ---------------------------------------------------------------------------
# Datenklassen-Katalog fuer {datenklassen}
# ---------------------------------------------------------------------------

def _short(text: str) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= VALUE_MAX_CHARS else text[:VALUE_MAX_CHARS - 1] + "…"


def datenklassen_text(db: Session, max_chars: int = DATENKLASSEN_MAX_CHARS) -> str:
    """Datenklassen als Liste "Pfad: Wert | Wert | …"; je Knoten hoechstens einige Werte, insgesamt gekuerzt."""
    nodes = db.query(DataNode).order_by(DataNode.sort_order, DataNode.id).all()
    by_parent: Dict[Optional[int], List[DataNode]] = {}
    for n in nodes:
        by_parent.setdefault(n.parent_id, []).append(n)

    lines: List[str] = []

    def walk(parent_id: Optional[int], path: List[str]) -> None:
        for n in by_parent.get(parent_id, []):
            p = path + [n.name]
            vals = [v.value for v in n.values]
            if vals:
                shown = " | ".join(_short(v) for v in vals[:DATENKLASSEN_MAX_VALUES])
                more = f" | … (+{len(vals) - DATENKLASSEN_MAX_VALUES})" if len(vals) > DATENKLASSEN_MAX_VALUES else ""
                lines.append(f"- {' > '.join(p)}: {shown}{more}")
            walk(n.id, p)

    walk(None, [])
    if not lines:
        return "-"
    out, used = [], 0
    for line in lines:
        if used + len(line) + 1 > max_chars:
            out.append(f"- … (+{len(lines) - len(out)})")
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Ausfuehren
# ---------------------------------------------------------------------------

@dataclass
class StepResult:
    index: int
    role: str
    name: str
    provider_name: str
    model: str
    output: str
    input_tokens: int
    output_tokens: int
    truncated: bool = False
    seconds: float = 0.0
    prompt_hash: str = ""      # Fingerabdruck der Prompt-Vorlage dieses Schritts (Wiederholbarkeit)
    max_tokens: int = 0


@dataclass
class ChainRun:
    steps: List[StepResult] = field(default_factory=list)
    result: Optional[Any] = None          # geparstes JSON des letzten Schritts
    raw_result: str = ""
    error: Optional[str] = None           # Fehlercode, wenn die Kette abgebrochen ist
    failed_step: Optional[int] = None

    @property
    def total_tokens(self) -> int:
        return sum(s.input_tokens + s.output_tokens for s in self.steps)


_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def parse_json(text: str) -> Optional[Any]:
    """JSON aus der Antwort lesen; toleriert Markdown-Codeblock und Text vor/nach dem Objekt."""
    t = text.strip()
    m = _FENCE_RE.match(t)
    if m:
        t = m.group(1)
    try:
        return json.loads(t)
    except ValueError:
        pass
    start, end = t.find("{"), t.rfind("}")
    if 0 <= start < end:
        try:
            return json.loads(t[start:end + 1])
        except ValueError:
            return None
    return None


def run_chain(db: Session, user: User, provider: AiProvider, requirement: str, language: str = "de",
              steps: Optional[List[StepSpec]] = None, purpose: str = "analysis",
              on_step: Optional[Callable[[StepResult], None]] = None, chain: str = "values",
              categories: str = "", on_start: Optional[Callable[[int, str], None]] = None,
              extra: Optional[Dict[str, str]] = None) -> ChainRun:
    """Fuehrt die Kette aus. Fehler brechen ab; bisherige Schritte bleiben im Ergebnis erhalten.

    ``categories`` fuellt ``{kategorien}`` (gepruefte Kategorien und Werte fuer die Regel-Kette),
    ``extra`` weitere Platzhalter (Review-Kette: ``kriterien``, ``badwords``, ``checkliste``)."""
    if steps is None:
        steps, _ = load_chain(db, chain)
    validate_chain(steps, chain)
    language = language if language in LANGUAGE_NAMES else "de"

    run = ChainRun()
    draft = ""
    critiques: List[str] = []
    history: List[str] = []
    catalogue: Optional[str] = None

    for i, step in enumerate(steps):
        template = step.prompt(language)
        if catalogue is None and "{datenklassen}" in template:
            catalogue = datenklassen_text(db)
        values = {
            "anforderung": requirement,
            "datenklassen": catalogue or "",
            "kategorien": categories or "-",
            "entwurf": draft or "-",
            "kritik": "\n\n".join(critiques) or "-",
            "verlauf": "\n\n".join(history) or "-",
            "sprache": LANGUAGE_NAMES[language],
            "kriterien": "-", "badwords": "-", "checkliste": "-", "muster": "-", "invest": "-",
            **(extra or {}),
        }
        prompt = render(template, values)
        if on_start:
            on_start(i, step.name or step.role)
        step_provider = provider
        if step.provider_id and step.provider_id != provider.id:
            step_provider = db.get(AiProvider, step.provider_id) or provider
        started = time.monotonic()
        try:
            res = service.call(db, user, step_provider, [Message("user", prompt)], purpose=purpose,
                               max_tokens=step.max_tokens, json_mode=step.role == "merger",
                               analysis_tokens_used=run.total_tokens)
        except service.AiAccessError as exc:
            run.error, run.failed_step = exc.code, i
            return run
        except AiError as exc:
            run.error, run.failed_step = exc.code, i
            return run

        sr = StepResult(index=i, role=step.role, name=step.name, provider_name=step_provider.name,
                        model=step_provider.model, output=res.text, input_tokens=res.input_tokens,
                        output_tokens=res.output_tokens, truncated=bool(getattr(res, "truncated", False)),
                        seconds=round(time.monotonic() - started, 1), prompt_hash=prompt_hash(template),
                        max_tokens=step.max_tokens)
        run.steps.append(sr)
        if on_step:
            on_step(sr)
        label = step.name or step.role
        history.append(f"### {label}\n{res.text}")
        if step.role == "critic":
            critiques.append(f"{label}:\n{res.text}" if len([s for s in steps if s.role == "critic"]) > 1 else res.text)
        else:
            draft = res.text
            critiques = []

    run.raw_result = draft
    run.result = parse_json(draft)
    if not isinstance(run.result, dict):   # das Ergebnis muss ein JSON-Objekt sein
        run.result = None
    if run.result is None:
        # Abgeschnittene Antwort (Token-Grenze) ist die haeufigste Ursache: eigener Hinweis
        run.error = "truncated" if run.steps and run.steps[-1].truncated else "bad_json"
        run.failed_step = len(steps) - 1
    return run
