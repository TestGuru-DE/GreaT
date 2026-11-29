"""Ziele der Entscheidungstabellen-Constraints (E, O, I, R, M) fuer Modelldatei und Sicherung.

In der Datenbank verweisen die Ziele auf Kategorie-IDs: Liste fuer E/O/I, {"from", "to"} fuer R/M.
In Modelldatei und Sicherung stehen stattdessen Kategorienamen, weil die IDs beim Import oder
Wiederherstellen neu vergeben werden. Aeltere Dateien mit IDs werden weiter gelesen, wenn die
IDs im Zielprojekt existieren; sonst wird der Constraint uebersprungen.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

Targets = Any  # list[str|int] | dict[str, str|int]


def targets_to_names(targets: Targets, id_to_name: Dict[int, str]) -> Optional[Targets]:
    """IDs -> Namen. None, wenn ein Ziel nicht mehr existiert."""
    def one(x):
        return id_to_name.get(x) if isinstance(x, int) else None
    if isinstance(targets, list):
        names = [one(x) for x in targets]
        return None if None in names else names
    if isinstance(targets, dict):
        names = {k: one(v) for k, v in targets.items() if k in ("from", "to")}
        return None if None in names.values() or len(names) != 2 else names
    return None


def targets_from_names(targets: Targets, name_to_id: Dict[str, int], valid_ids: Iterable[int]) -> Optional[Targets]:
    """Namen (oder alte IDs) -> IDs des Zielprojekts. None, wenn ein Ziel nicht aufloesbar ist."""
    valid = set(valid_ids)

    def one(x):
        if isinstance(x, str):
            return name_to_id.get(x)
        if isinstance(x, int) and not isinstance(x, bool) and x in valid:
            return x
        return None
    if isinstance(targets, list):
        ids = [one(x) for x in targets]
        return None if not ids or None in ids else ids
    if isinstance(targets, dict):
        ids = {k: one(targets.get(k)) for k in ("from", "to")}
        return None if None in ids.values() else ids
    return None
