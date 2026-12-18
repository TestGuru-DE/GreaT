"""Textimport und Zitatsuche: lange Leerzeichenfolgen duerfen den Server nicht blockieren.

Regulaere Ausdruecke halten waehrend der Suche den GIL; eine langsame Suche haelt alle Anfragen auf.
"""
import re
import time

import pytest

from app.ai.analysis_run import locate, strip_kind_suffix
from app.ai.importer import parse_markdown, parse_text


def _seconds(func, *args):
    start = time.perf_counter()
    func(*args)
    return time.perf_counter() - start


@pytest.mark.parametrize("line", ["# a" + " " * 3000 + "b", "# a" + " #" * 3000 + "b", "#" + " " * 3000 + "\nb"],
                         ids=["leerzeichen", "rauten", "ohne-titel"])
def test_markdown_heading_is_fast(line):
    assert _seconds(parse_markdown, line, "Text") < 1


def test_maximum_import_size_is_fast():
    assert _seconds(parse_text, "# a" + " " * 999_000 + "b", "Text", "auto") < 2


def test_quote_search_is_fast():
    assert _seconds(locate, "Ein ganz anderer Text", "a" + " " * 40_000 + "b") < 1


def test_kind_suffix_is_fast():
    assert _seconds(strip_kind_suffix, "a" + " " * 60_000 + "b") < 1


@pytest.mark.parametrize("line", [
    "# Titel", "## Titel ##", "### Titel   ", "# Titel #  ", "# a # b", "# a # #", "# C#", "# #", "# ##", "#\tTab",
    "#   viele   Leerzeichen   innen ##", "###### Ebene 6", "####### Ebene 7", "#kein Titel", "#", "# ", " # eingerueckt",
    "# Größe × Höhe #"])
def test_headings_are_recognized_as_before(line):
    """Vergleich mit dem urspruenglichen Ausdruck."""
    old = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
    items = parse_markdown(f"Einleitung\n{line}\nInhalt", "Datei")
    if old is None:
        assert [i.title for i in items] == ["Datei"]
    else:
        assert [i.title for i in items] == ["Datei", old.group(2).strip()]
        assert items[1].text == "Inhalt"


@pytest.mark.parametrize("name,expected", [
    ("bis 2 kg (gültig)", "bis 2 kg"), ("bis 2 kg   [INVALID]  ", "bis 2 kg"), ("(valid)", ""), ("a (valid) b", "a (valid) b"),
    ("a(ungueltig)", "a"), ("", "")])
def test_kind_suffix_result_is_unchanged(name, expected):
    assert strip_kind_suffix(name) == expected


@pytest.mark.parametrize("quote", ["Gewicht bis   …   Porto 5 Euro", "Gewicht bis ... Porto 5 Euro", "Gewicht bis :  Porto 5 Euro"])
def test_quote_with_ellipsis_is_found(quote):
    text = "Vorher. Gewicht bis 2 kg kostet Porto 5 Euro. Nachher."
    start, end = locate(text, quote)
    assert text[start:end] == "Gewicht bis 2 kg kostet Porto 5 Euro"
