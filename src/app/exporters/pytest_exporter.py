"""REQ-6011: pytest Export (.py).

Datei mit @pytest.mark.parametrize ueber alle Kategorien.
"""
from __future__ import annotations

import re

from .base import BaseExporter, metadata_comment, single_line, sorted_testcases, unique_names

# Python-Reserved-Worte die nicht als Variablenname verwendet werden duerfen
PYTHON_RESERVED = {
    "False", "None", "True", "and", "as", "assert", "async", "await",
    "break", "class", "continue", "def", "del", "elif", "else", "except",
    "finally", "for", "from", "global", "if", "import", "in", "is",
    "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
    "try", "while", "with", "yield",
}

# Builtin-Funktionen/Klassen die kollidieren koennen
PYTHON_BUILTINS = {
    "os", "sys", "io", "str", "int", "float", "list", "dict", "set",
    "tuple", "bool", "type", "len", "print", "input", "open", "file",
    "value", "test", "case", "name", "id", "class", "method", "function",
    "pytest",  # wuerde im Testkoerper das Modul verdecken (pytest.skip)
}


class PytestExporter(BaseExporter):
    """Export als pytest-Testdatei."""

    name = "pytest"
    file_extension = ".py"
    media_type = "text/x-python"

    def render(self, generation_view: dict, options: dict) -> bytes:
        lines: list[str] = [
            f"# {metadata_comment(generation_view, options)}",
            "",
            '"""Auto-generated test file by G.R.E.A.T."""',
            "import pytest",
            "",
        ]

        categories = generation_view.get("categories", [])
        result_set = set(generation_view.get("result_categories", []))
        inputs = [c for c in categories if c not in result_set]
        results = [c for c in categories if c in result_set]
        testcases = sorted_testcases(generation_view.get("testcases", []))  # BUG A-12

        # BUG A-12: eindeutige Bezeichner ("a b" und "a-b" -> a_b, a_b_2); erwartete Ergebnisse
        # heissen expected_<Kategorie> und kollidieren nicht mit den Eingaben
        all_names = unique_names(
            inputs + results,
            lambda c: ("expected_" if c in result_set else "") + to_python_identifier(c),
        )
        input_vars, expected_vars = all_names[:len(inputs)], all_names[len(inputs):]

        # Mapping-Kommentar
        mapping_parts = [f"{vn} -> {single_line(cn)}" for vn, cn in zip(all_names, inputs + results)]
        lines.append(f"# Mapping: {', '.join(mapping_parts)}")
        if any(tc.get("has_error_value") for tc in testcases):
            lines.append('# Negative tests (with an error value) carry the marker "negative":')
            lines.append('#   pytest -m negative  /  pytest -m "not negative"')
            lines.append("# Register it to avoid warnings, e.g. in pytest.ini: markers = negative: test with an error value")
        lines.append("")

        if not all_names:
            lines.append("def test_generated():")
            lines.append('    pytest.skip("Model has no categories")')
            lines.append("")
            return "\n".join(lines).encode("utf-8")

        # Anbindung an das System unter Test: einzige Stelle, die der Nutzer ausfuellt
        lines.append(f"def run_system_under_test({', '.join(input_vars)}):")
        lines.append('    """Call the system under test with the inputs.')
        if results:
            lines.append("")
            lines.append("    Return the actual results as a dict {result category: value}, e.g.")
            # Im Docstring zusaetzlich " escapen, damit ein Name den Docstring nicht beendet (BUG A-02)
            example = ", ".join(
                f"'{escape_python_string(single_line(r)).replace(chr(34), chr(92) + chr(34))}': ..." for r in results)
            lines.append(f"    {{{example}}}")
        lines.append('    """')
        lines.append('    pytest.skip("run_system_under_test() is not implemented yet")')
        lines.append("")
        lines.append("")

        lines.append(f'@pytest.mark.parametrize("{", ".join(all_names)}", [')
        for tc in testcases:
            values = [f"'{escape_python_string(tc['assignments'].get(cat, ''))}'" for cat in inputs + results]
            extra = ", marks=pytest.mark.negative" if tc.get("has_error_value") else ""
            tc_id = escape_python_string(tc.get("name", ""))
            lines.append(f"    pytest.param({', '.join(values)}{extra}, id='{tc_id}'),")
        lines.append("])")

        lines.append(f"def test_generated({', '.join(all_names)}):")
        call = f"run_system_under_test({', '.join(input_vars)})"
        if results:
            lines.append(f"    actual = {call}")
            for cat, var in zip(results, expected_vars):
                key = escape_python_string(cat)
                lines.append(f"    if {var}:  # empty = no expected result for this test case")
                lines.append(f"        assert actual['{key}'] == {var}")
        else:
            lines.append(f"    {call}  # no result categories in the model: nothing to compare")
        lines.append("")

        return "\n".join(lines).encode("utf-8")


def to_python_identifier(name: str) -> str:
    """Konvertiert Kategoriename in gueltigen Python-Bezeichner.

    - Umlaute -> ASCII (ae, oe, ue, ss)
    - Leerzeichen/Sonderzeichen -> _
    - Reserved-Worte/Builtins -> _ suffix
    """
    # Umlaute ersetzen
    name = name.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    name = name.replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue")
    name = name.replace("ß", "ss")

    # Nur alphanumerische Zeichen und Unterstriche
    name = re.sub(r"[^a-zA-Z0-9_]", "_", name)

    # Fuhrende Unterstriffe/Ziffern entfernen
    name = re.sub(r"^[_0-9]+", "", name)

    # Falls leer: Fallback
    if not name:
        name = "param"

    # Reserved-Worte und Builtins: _ suffix
    if name in PYTHON_RESERVED or name in PYTHON_BUILTINS:
        name += "_"

    return name


def escape_python_string(value: str) -> str:
    """Escapes Zeichen fuer ein Python-String-Literal in einfachen Anfuehrungszeichen.

    BUG A-02: Neben Backslash, Quote und \\n/\\r/\\t werden alle weiteren Steuer- und
    Zeilentrennzeichen (\\x00-\\x1f, \\x7f, \\x85, U+2028, U+2029) als Escape-Sequenz
    ausgegeben. Das Literal bleibt damit immer einzeilig und ergibt exakt den Originalwert.
    """
    out = []
    for ch in value:
        if ch == "\\":
            out.append("\\\\")
        elif ch == "'":
            out.append("\\'")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 0x20 or ch in "\x7f\x85":
            out.append(f"\\x{ord(ch):02x}")
        elif ch in "  ":
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    return "".join(out)