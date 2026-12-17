"""Gespeicherte Entscheidungstabelle: speichern, laden, in Testfaelle uebernehmen, exportieren.

Die Entscheidungstabelle (REQ-5000 ff.) lag bisher nur im Browser. Sie wird jetzt je Projekt
gespeichert und kann
- in eine normale Generierung umgewandelt werden (ein Testfall je Regel; Ursachen werden
  Eingabewerte, Wirkungen das erwartete Ergebnis). Damit stehen alle Exportformate zur Verfuegung.
- als Tabelle (Bedingungen/Aktionen als Zeilen, Regeln als Spalten) exportiert werden:
  CSV, Excel, Markdown.

Zellwerte:
- Ursachen: "Y" / "N" (binaer), "-" (Don't Care) oder ein Wert der Kategorie (Extended Entry)
- Wirkungen: "X" (Aktion), None/"" (keine Aktion), "-" (Don't Care) oder Text (Text-Modus)
"""
from __future__ import annotations

import csv
import io
import json
from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from . import generation_snapshot, models, value_references

DONT_CARE = "-"
_WORDS = {
    "de": {"any": "beliebig", "yes": "ja", "no": "nein", "rule": "Regel", "conditions": "Bedingungen",
           "actions": "Aktionen", "generation": "Entscheidungstabelle"},
    "en": {"any": "any", "yes": "yes", "no": "no", "rule": "Rule", "conditions": "Conditions",
           "actions": "Actions", "generation": "Decision table"},
}


def _words(lang: str) -> dict:
    return _WORDS.get(lang, _WORDS["de"])


# ---------------------------------------------------------------------------
# Kategorien
# ---------------------------------------------------------------------------

def _categories(db: Session, project_id: int, kind: str) -> list[models.Category]:
    return (
        db.query(models.Category)
        .filter(models.Category.project_id == project_id, models.Category.category_type == kind)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )


def _values(db: Session, category_id: int) -> list[str]:
    return [
        v.value for v in db.query(models.Value)
        .filter(models.Value.category_id == category_id)
        .order_by(models.Value.order_index, models.Value.id)
    ]


# ---------------------------------------------------------------------------
# Speichern und laden
# ---------------------------------------------------------------------------

def _clean_rules(rules: list[dict], cause_ids: set[str], effect_ids: set[str]) -> list[dict]:
    """Nur Zellen bekannter Kategorien behalten; Regeln fortlaufend nummerieren."""
    cleaned = []
    for index, rule in enumerate(rules, start=1):
        causes = {str(k): ("" if v is None else str(v)) for k, v in (rule.get("causes") or {}).items()
                  if str(k) in cause_ids}
        effects = {str(k): (None if v in (None, "") else str(v)) for k, v in (rule.get("effects") or {}).items()
                   if str(k) in effect_ids}
        cleaned.append({"id": index, "causes": causes, "effects": effects})
    return cleaned


def load_state(db: Session, project_id: int) -> dict:
    """Gespeicherte Tabelle mit aktuellen Ursachen/Wirkungen; leer, wenn nichts gespeichert ist.

    "stale" = True, wenn sich die Ursachen seit dem Speichern geaendert haben
    (die Tabelle sollte dann neu erzeugt werden).
    """
    causes = _categories(db, project_id, "cause")
    effects = _categories(db, project_id, "effect")
    state = db.get(models.DecisionTableState, project_id)
    effect_mode = state.effect_mode if state else "binary"
    rules = json.loads(state.data).get("rules", []) if state else []
    cause_ids = {str(c.id) for c in causes}
    stale = bool(rules) and any(set(r.get("causes", {})) != cause_ids for r in rules)
    effect_list = []
    for e in effects:
        item: dict[str, Any] = {"id": e.id, "name": e.name}
        if effect_mode == "text":
            item["values"] = _values(db, e.id)
        effect_list.append(item)
    return {
        "causes": [{"id": c.id, "name": c.name, "values": ["Y", "N"]} for c in causes],
        "effects": effect_list,
        "rules": rules,
        "effect_mode": effect_mode,
        "saved": state is not None,
        "stale": stale,
        "updated_at": state.updated_at.isoformat() if state and state.updated_at else None,
    }


def save_state(db: Session, project_id: int, rules: list[dict], effect_mode: str,
               commit: bool = True) -> Optional[dict]:
    """Speichert die Tabelle (ersetzt die bisherige). commit=False: nur flush (Teil einer Transaktion)."""
    if effect_mode not in ("binary", "text"):
        raise HTTPException(status_code=422, detail={"code": "invalid_effect_mode",
                                                     "detail": "effect_mode muss binary oder text sein"})
    cause_ids = {str(c.id) for c in _categories(db, project_id, "cause")}
    effect_ids = {str(c.id) for c in _categories(db, project_id, "effect")}
    cleaned = _clean_rules(rules, cause_ids, effect_ids)
    state = db.get(models.DecisionTableState, project_id)
    if state is None:
        state = models.DecisionTableState(project_id=project_id)
        db.add(state)
    state.effect_mode = effect_mode
    state.data = json.dumps({"rules": cleaned}, ensure_ascii=False)
    if not commit:
        db.flush()
        return None
    db.commit()
    return load_state(db, project_id)


# ---------------------------------------------------------------------------
# Namensbasierte Form fuer Backup und Modelldatei
# ---------------------------------------------------------------------------

def state_to_named(db: Session, project_id: int) -> Optional[dict]:
    """{"effectMode": ..., "rules": [{"causes": {Name: Wert}, "effects": {Name: Wert}}]} oder None."""
    state = db.get(models.DecisionTableState, project_id)
    if state is None:
        return None
    names = {str(c.id): c.name for c in db.query(models.Category).filter(models.Category.project_id == project_id)}
    rules = []
    for rule in json.loads(state.data).get("rules", []):
        rules.append({
            "causes": {names[k]: v for k, v in rule.get("causes", {}).items() if k in names},
            "effects": {names[k]: v for k, v in rule.get("effects", {}).items() if k in names},
        })
    return {"effectMode": state.effect_mode, "rules": rules}


def state_from_named(db: Session, project_id: int, named: Optional[dict], commit: bool = True) -> None:
    """Gegenstueck zu state_to_named (Kategorien muessen bereits angelegt sein)."""
    if not named:
        return
    db.flush()
    ids = {c.name: str(c.id) for c in db.query(models.Category).filter(models.Category.project_id == project_id)}
    rules = [
        {
            "causes": {ids[k]: v for k, v in (rule.get("causes") or {}).items() if k in ids},
            "effects": {ids[k]: v for k, v in (rule.get("effects") or {}).items() if k in ids},
        }
        for rule in named.get("rules", [])
    ]
    save_state(db, project_id, rules, named.get("effectMode") or named.get("effect_mode") or "binary", commit=commit)


# ---------------------------------------------------------------------------
# In Testfaelle uebernehmen
# ---------------------------------------------------------------------------

def _two_values(db: Session, category: models.Category, lang: str) -> tuple[str, str]:
    """Werte fuer Ja/Nein: die ersten beiden Werte der Kategorie, sonst ja/nein."""
    values = _values(db, category.id)
    if len(values) >= 2:
        return values[0], values[1]
    w = _words(lang)
    return w["yes"], w["no"]


def _cause_value(raw: str, yes_no: tuple[str, str], lang: str) -> str:
    if raw == DONT_CARE:
        return _words(lang)["any"]
    if raw == "Y":
        return yes_no[0]
    if raw == "N":
        return yes_no[1]
    return raw


def _effect_value(raw: Optional[str], effect_mode: str, yes_no: tuple[str, str], lang: str) -> str:
    if raw == DONT_CARE:
        return _words(lang)["any"]
    if effect_mode == "binary" and raw in ("X", None, ""):
        return yes_no[0] if raw == "X" else yes_no[1]
    return raw or ""


def create_generation(db: Session, project_id: int, lang: str = "de") -> models.Generation:
    """Ein Testfall je Regel: Ursachen als Eingaben, Wirkungen als erwartetes Ergebnis.

    Don't Care (-) wird als "beliebig" uebernommen (ein Testfall je Regel, nicht aufgefaechert).
    """
    state = db.get(models.DecisionTableState, project_id)
    rules = json.loads(state.data).get("rules", []) if state else []
    if not rules:
        raise HTTPException(status_code=400, detail={
            "code": "decision_table_empty",
            "detail": "Es gibt keine gespeicherte Entscheidungstabelle. Bitte zuerst Regeln generieren."})
    causes = _categories(db, project_id, "cause")
    effects = _categories(db, project_id, "effect")
    if load_state(db, project_id)["stale"]:
        raise HTTPException(status_code=409, detail={
            "code": "decision_table_stale",
            "detail": "Die Ursachen haben sich seit dem Speichern geaendert. Bitte die Tabelle neu generieren."})

    yes_no = {c.id: _two_values(db, c, lang) for c in causes + effects}
    generation = models.Generation(project_id=project_id, strategy="decision_table",
                                   name=_words(lang)["generation"])
    generation_snapshot.stamp(db, generation)
    db.add(generation)
    db.flush()
    for index, rule in enumerate(rules, start=1):
        testcase = models.TestCase(generation_id=generation.id, name=f"TC_{index}", origin="generated")
        db.add(testcase)
        db.flush()
        for cause in causes:
            raw = rule.get("causes", {}).get(str(cause.id), "")
            db.add(models.TestCaseValue(testcase_id=testcase.id, category_id=cause.id, category_name=cause.name,
                                        value=_cause_value(raw, yes_no[cause.id], lang)))
        for effect in effects:
            raw = rule.get("effects", {}).get(str(effect.id))
            db.add(models.TestCaseValue(testcase_id=testcase.id, category_id=effect.id, category_name=effect.name,
                                        value=_effect_value(raw, state.effect_mode, yes_no[effect.id], lang)))
    value_references.link_generations(db, [generation.id])
    from .routers.api_coverage import store_generation_coverage
    store_generation_coverage(db, generation)
    db.commit()
    db.refresh(generation)
    return generation


# ---------------------------------------------------------------------------
# Tabelle als Datei
# ---------------------------------------------------------------------------

def matrix(db: Session, project_id: int, lang: str = "de") -> list[list[str]]:
    """Klassische Darstellung: Kopf "Regel | R1 ...", dann Bedingungen, dann Aktionen."""
    state = load_state(db, project_id)
    if not state["rules"]:
        raise HTTPException(status_code=400, detail={
            "code": "decision_table_empty",
            "detail": "Es gibt keine gespeicherte Entscheidungstabelle. Bitte zuerst Regeln generieren."})
    w = _words(lang)
    rules = state["rules"]
    rows = [[w["rule"]] + [f"R{r['id']}" for r in rules]]
    rows.append([w["conditions"]] + [""] * len(rules))
    for cause in state["causes"]:
        rows.append([cause["name"]] + [r.get("causes", {}).get(str(cause["id"]), "") for r in rules])
    rows.append([w["actions"]] + [""] * len(rules))
    for effect in state["effects"]:
        rows.append([effect["name"]] + [r.get("effects", {}).get(str(effect["id"])) or "" for r in rules])
    return rows


def render_matrix(rows: list[list[str]], fmt: str) -> tuple[bytes, str, str]:
    """(Inhalt, Media-Type, Dateiendung) fuer csv, xlsx oder markdown."""
    from .export_utils import escape_spreadsheet_value

    if fmt == "csv":
        out = io.StringIO(newline="")
        writer = csv.writer(out, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_ALL)
        for row in rows:
            # "-" (Don't Care) ist keine Formel und bleibt unveraendert
            writer.writerow([c if c == DONT_CARE else escape_spreadsheet_value(c) for c in row])
        return out.getvalue().encode("utf-8-sig"), "text/csv", ".csv"
    if fmt == "markdown":
        def cell(value: str) -> str:
            return str(value).replace("|", "\\|").replace("\n", " ")
        lines = ["| " + " | ".join(cell(c) for c in rows[0]) + " |",
                 "|" + "---|" * len(rows[0])]
        for row in rows[1:]:
            if all(c == "" for c in row[1:]):
                lines.append("| **" + cell(row[0]) + "** |" + " |" * (len(row) - 1))
            else:
                lines.append("| " + " | ".join(cell(c) for c in row) + " |")
        return ("\n".join(lines) + "\n").encode("utf-8"), "text/markdown", ".md"
    if fmt == "xlsx":
        from openpyxl import Workbook
        from openpyxl.styles import Font

        wb = Workbook()
        ws = wb.active
        ws.title = rows[0][0]
        for row in rows:
            ws.append([c if c == DONT_CARE else escape_spreadsheet_value(c) for c in row])
        for cell_ in ws[1]:
            cell_.font = Font(bold=True)
        for row_cells in ws.iter_rows(min_row=2):
            if all((c.value or "") == "" for c in row_cells[1:]):
                row_cells[0].font = Font(bold=True)
        ws.column_dimensions["A"].width = max(12, max(len(str(r[0])) for r in rows) + 2)
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx"
    raise HTTPException(status_code=422, detail={"code": "invalid_export_format", "detail": "Unbekanntes Exportformat"})
