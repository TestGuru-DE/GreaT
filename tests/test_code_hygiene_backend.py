"""Code-Hygiene im Backend (statische Prüfungen ohne Zusatzwerkzeuge).

- SQLAlchemy-Vergleiche mit True/False/None über .is_() statt == (E711/E712)
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent / "src" / "app"
# Dateien, die in dieser Runde nicht geändert werden (eigene Zuständigkeit)
EXCLUDED = ("auth_", "routers/auth.py", "middleware/", "rate_limiter.py", "password_policy.py", "config.py",
            "concurrency.py", "api_constraints.py")
COLUMN_COMPARE = re.compile(r"\b(?:models\.)?[A-Z]\w*\.\w+ == (?:True|False|None)\b")


def _sources():
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if not any(x in rel for x in EXCLUDED):
            yield rel, path.read_text(encoding="utf-8")


def test_no_equality_comparison_with_bool_or_none_on_columns():
    hits = [f"{rel}:{i}" for rel, text in _sources()
            for i, line in enumerate(text.splitlines(), 1) if COLUMN_COMPARE.search(line)]
    assert hits == []

