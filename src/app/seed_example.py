"""Beispielprojekte – REQ-4017.

Quelle sind die Modelldateien unter examples/ (Format REQ-6013). Sie werden
beim ersten Start und nach dem Zuruecksetzen der Datenbank importiert:

- Portoberechnung (Beispiel): Kombinatorik mit Ergebnis-Kategorie "Portopreis"
- Lieferbedingungen – Regeln: Abhaengig-, Verboten- und Kombinieren-Regeln
- Versandkosten – Constraints: logische Constraints mit und/oder/nicht
- Retourenabwicklung – Entscheidungstabelle: Ursachen und Wirkungen

Dazu Beispiel-Analysen der KI-Anforderungs-Analyse unter examples/analysen/ (nur die Anforderungen:
User Story mit Akzeptanzkriterien, Given/When/Then-Feature, Prosatext mit ATDD-Tabelle).

Ein Merker in app_state ("examples_version") verhindert, dass Beispiele, die der
Nutzer geloescht hat, bei jedem Neustart wiederkommen. Kommen neue Beispiele hinzu,
wird EXAMPLES_VERSION erhoeht; dann werden nur fehlende Beispiele ergaenzt.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import AppState, Category, DecisionTableState, Project

log = logging.getLogger(__name__)

EXAMPLE_PROJECT_NAME = "Portoberechnung (Beispiel)"


def _examples_dir() -> Path:
    """Ordner der Beispielmodelle; in der gepackten EXE im Entpackordner von PyInstaller."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "examples"
    return Path(__file__).resolve().parents[2] / "examples"


EXAMPLES_DIR = _examples_dir()
EXAMPLES_VERSION = "5"
_STATE_KEY = "examples_version"


def example_files() -> list[Path]:
    """Alle Beispiel-Modelldateien in fester Reihenfolge."""
    return sorted(EXAMPLES_DIR.glob("*.great.yaml"))


def _fix_legacy_porto_result(db: Session) -> None:
    """Aeltere Installationen: "Portopreis (Ergebnis)" war keine echte Ergebnis-Kategorie."""
    project = db.query(Project).filter(Project.name == EXAMPLE_PROJECT_NAME).first()
    if project is None:
        return
    category = (
        db.query(Category)
        .filter(Category.project_id == project.id, Category.name == "Portopreis (Ergebnis)")
        .first()
    )
    if category is not None and not category.is_result:
        category.name = "Portopreis"
        category.is_result = True
        db.commit()


def seed_example_project(db: Session, force: bool = False) -> list[str]:
    """Legt fehlende Beispielprojekte an (einmal je EXAMPLES_VERSION, oder immer mit force).

    Returns:
        Namen der neu angelegten Projekte.
    """
    from app import model_io

    state = db.get(AppState, _STATE_KEY)
    if not force and state is not None and state.value == EXAMPLES_VERSION:
        return []

    _fix_legacy_porto_result(db)

    created: list[str] = []
    files = example_files()
    if not files:
        log.warning("Keine Beispielprojekte gefunden unter %s", EXAMPLES_DIR)
    for path in files:
        try:
            model = model_io.from_yaml(path.read_text(encoding="utf-8"))
            from app.name_validation import find_project_by_name
            exists = find_project_by_name(db, model.project_name)
            if exists:
                exists.is_example = True
                # Bestehendes Beispiel ohne Projektinformationen: einmalig ergaenzen
                if model.project_info is not None and not exists.info_json:
                    from app.project_info import dump_info
                    exists.info_json = dump_info(model.project_info)
                # Bestehendes Beispiel: gespeicherte Entscheidungstabelle einmalig nachtragen
                if model.decision_table is not None and db.get(DecisionTableState, exists.id) is None:
                    from app.services_decision_table_state import state_from_named
                    state_from_named(db, exists.id, model.decision_table.model_dump(by_alias=True))
                continue
            project = model_io.apply_model(db, None, model.model_dump(mode="json"), "dict")
            project.is_example = True
            # Beispiele sind fuer alle Nutzer sichtbar
            from app.project_access import share_with_all_users
            share_with_all_users(db, [project.id])
            db.commit()
            created.append(project.name)
        except Exception:  # noqa: BLE001 - ein defektes Beispiel darf den Start nicht verhindern
            db.rollback()
            log.exception("Beispielprojekt %s konnte nicht angelegt werden", path.name)

    if state is None:
        state = AppState(key=_STATE_KEY, value=EXAMPLES_VERSION)
        db.add(state)
    else:
        state.value = EXAMPLES_VERSION
    db.commit()
    return created


# ---------------------------------------------------------------------------
# Beispiel-Analysen der KI-Anforderungs-Analyse
# ---------------------------------------------------------------------------

ANALYSES_DIR = EXAMPLES_DIR / "analysen"
ANALYSES_VERSION = "1"
_ANALYSES_STATE_KEY = "example_analyses_version"


def example_analyses() -> list[dict]:
    """Eintraege aus examples/analysen/beispiele.yaml (Titel, Beschreibung, Datei, Importmodus)."""
    import yaml

    manifest = ANALYSES_DIR / "beispiele.yaml"
    if not manifest.is_file():
        return []
    return [e for e in (yaml.safe_load(manifest.read_text(encoding="utf-8")) or []) if isinstance(e, dict)]


def seed_example_analyses(db: Session, force: bool = False) -> list[str]:
    """Legt fehlende Beispiel-Analysen an: nur die importierten Anforderungen, keine KI-Laeufe.

    Wie bei den Beispielprojekten verhindert ein Merker, dass geloeschte Beispiele wiederkommen;
    eine Analyse mit gleichem Titel wird nicht doppelt angelegt.
    Returns:
        Titel der neu angelegten Analysen.
    """
    from app.ai import importer
    from app.models.ai import AiAnalysis, AiRequirement

    state = db.get(AppState, _ANALYSES_STATE_KEY)
    if not force and state is not None and state.value == ANALYSES_VERSION:
        return []

    def add(analysis_id: int, item, parent_id, pos: int, source_name: str, source_kind: str) -> None:
        r = AiRequirement(analysis_id=analysis_id, parent_id=parent_id, position=pos, key=item.key,
                          title=(item.title or "")[:300], text=item.text, source_name=source_name[:255],
                          source_kind=source_kind, source_ref=(item.source_ref or None) and item.source_ref[:200])
        db.add(r)
        db.flush()
        for i, c in enumerate(item.children):
            add(analysis_id, c, r.id, i, source_name, source_kind)

    created: list[str] = []
    for entry in example_analyses():
        title = str(entry.get("title") or "").strip()[:200]
        try:
            if not title or db.query(AiAnalysis.id).filter(AiAnalysis.title == title).first():
                continue
            path = ANALYSES_DIR / str(entry["file"])
            mode = entry.get("mode", "auto")
            items = importer.parse_file(path.name, path.read_bytes(), mode)
            if mode == "whole" and len(items) == 1:
                items[0].title = str(entry.get("requirement") or items[0].title)
                items[0].key = entry.get("key") or items[0].key
            a = AiAnalysis(title=title, description=entry.get("description"), language="de",
                           created_by_name="G.R.E.A.T.")
            db.add(a)
            db.flush()
            for i, it in enumerate(items):
                add(a.id, it, None, i, path.name, importer.kind_of(path.name))
            db.commit()
            created.append(title)
        except Exception:  # noqa: BLE001 - ein defektes Beispiel darf den Start nicht verhindern
            db.rollback()
            log.exception("Beispiel-Analyse %s konnte nicht angelegt werden", entry.get("file"))

    state = db.get(AppState, _ANALYSES_STATE_KEY)
    if state is None:
        db.add(AppState(key=_ANALYSES_STATE_KEY, value=ANALYSES_VERSION))
    else:
        state.value = ANALYSES_VERSION
    db.commit()
    return created
