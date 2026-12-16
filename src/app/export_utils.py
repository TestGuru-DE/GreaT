"""Export-Hilfsfunktionen fuer CSV/XLSX.

B-05: Schuetzt Werte vor Formel-Injection in Tabellenkalkulationen.
"""
from __future__ import annotations

import re
import zlib
from typing import Any

from fastapi import HTTPException

from .i18n.server_messages import MESSAGES

# Obergrenze fuer alle ausgeschriebenen Langwerte eines Exports zusammen
MAX_EXPORT_CONCRETE_CHARS = 50_000_000
EXPORT_TOO_LARGE = MESSAGES["export_too_large"][0]

# Regex fuer reine Zahlen (optional mit Vorzeichen und Dezimaltrenner . oder ,)
_NUMBER_RE = re.compile(r"^[+-]?\d+([.,]\d+)?$")

FORMULA_CHARS = ("=", "+", "-", "@", "\t", "\r")


def escape_spreadsheet_value(value: Any) -> Any:
    """Schuetzt Werte vor Formel-Injection in Tabellenkalkulationen.

    Wenn der Wert mit =, +, -, @, Tab oder CR beginnt, wird ein Apostroph
    vorangestellt, damit Excel/LibreOffice ihn als Text behandelt.

    Ausnahme: Reine Zahlen (z. B. -1, +5, -0,5) bleiben unveraendert.
    Nicht-String-Werte werden unveraendert zurueckgegeben.

    Args:
        value: Der zu escapende Wert (string, int, float, None, etc.)

    Returns:
        Den ggf. mit Apostroph vorangestellten String, oder den Originalwert
        wenn kein Escape benoetigt ist.
    """
    if not isinstance(value, str) or not value:
        return value

    # Reine Zahlen unveraendert lassen
    if _NUMBER_RE.match(value):
        return value

    # Formel-Startzeichen: mit Apostroph schuetzen
    if value[0] in FORMULA_CHARS:
        return f"'{value}"

    return value


class ConcreteValues:
    """REQ-6007 / Restbefund 9b-9c: Symbolische Langwerte (<STR len=N charset=X>) eines
    Testfall-Exports in echte Zeichenketten aufloesen. Je Export eine Instanz.

    Deterministisch: Der Seed haengt nur vom Platzhalter ab, derselbe Wert ergibt in jedem
    Export dieselbe Zeichenkette. Andere Werte bleiben unveraendert, ebenso ungueltige Platzhalter
    und solche ueber MAX_CONCRETE_LENGTH. Alle aufgeloesten Werte zusammen duerfen hoechstens
    `limit` Zeichen haben (sonst 422), damit kurze Platzhalter den Server nicht ueberlasten.
    """

    def __init__(self, limit: int | None = None):
        self._limit = MAX_EXPORT_CONCRETE_CHARS if limit is None else limit
        self._total = 0
        self._cache: dict[str, str] = {}

    def value(self, value: Any) -> Any:
        if not isinstance(value, str) or not value.startswith("<STR "):
            return value
        from combinatorics import symbolic_values

        try:
            symbolic = symbolic_values.parse_symbolic_value(value)
        except ValueError:  # unbekannter Zeichensatz, Laenge 0 oder nicht lesbar
            return value
        if symbolic is None or symbolic.length > symbolic_values.MAX_CONCRETE_LENGTH:
            return value
        self._total += symbolic.length
        if self._total > self._limit:
            raise HTTPException(status_code=422, detail=EXPORT_TOO_LARGE)
        if value not in self._cache:
            self._cache[value] = symbolic_values.concretize_symbolic(value, seed=zlib.crc32(value.encode("utf-8")))
        return self._cache[value]

    def assignments(self, assignments: dict) -> dict:
        """Alle Werte einer Belegung aufloesen."""
        return {k: self.value(v) for k, v in assignments.items()}


def content_disposition(filename: str) -> str:
    """Content-Disposition fuer Downloads: ASCII-Ersatzname plus UTF-8-Name (RFC 6266/5987).

    Anfuehrungszeichen, Steuerzeichen und Zeichen ausserhalb von ASCII koennen den Header nicht brechen.
    """
    from urllib.parse import quote
    ascii_name = "".join(c if 32 <= ord(c) < 127 and c not in '"\\' else "_" for c in filename) or "download"
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename, safe='')}"
