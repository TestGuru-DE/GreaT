"""Mindestversionen von Python und Node.js: Code, CI und Dokumentation passen zusammen.

Python 3.11 ist die kleinste unterstuetzte Version (starlette >= 1.3 verlangt sie),
Node.js 22.12 die kleinste fuer Vite/Vitest im Frontend.
"""
import ast
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MIN_PYTHON = (3, 11)


def _read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


@pytest.mark.parametrize("path", sorted((REPO / "src").rglob("*.py")), ids=lambda p: p.relative_to(REPO).as_posix())
def test_source_parses_with_minimum_python(path):
    ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path), feature_version=MIN_PYTHON)


def test_ci_tests_minimum_python():
    ci = _read(".github/workflows/ci.yml")
    assert re.search(r"python-version:.*['\"]3\.11['\"]", ci), "CI muss die Mindestversion Python 3.11 testen"


@pytest.mark.parametrize("rel", ["README.md", "INSTALLATION.md"])
def test_docs_name_minimum_versions(rel):
    text = _read(rel)
    assert "3.10" not in text
    assert "3.11" in text
    assert "22.12" in text
    assert "20 LTS" not in text


def test_frontend_engines_require_node_22_12():
    pkg = json.loads(_read("frontend/package.json"))
    lock = json.loads(_read("frontend/package-lock.json"))
    assert pkg.get("engines", {}).get("node") == ">=22.12.0"
    assert lock["packages"][""].get("engines", {}).get("node") == ">=22.12.0"
