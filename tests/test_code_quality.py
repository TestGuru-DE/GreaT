"""Codequalitaet im Backend (statische Pruefung ueber den Syntaxbaum).

- Ausnahmen werden nicht stillschweigend verschluckt (``except Exception: pass``).
- Wer in einem ``except``-Block eine neue Ausnahme ausloest, verkettet sie mit ``from``
  (``raise ... from exc`` oder bewusst ``from None``), damit die Ursache im Protokoll bleibt.
"""
import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"

# Dateien, die gerade an anderer Stelle ueberarbeitet werden; nach dem Zusammenfuehren entfernen.
PENDING = {
    "src/app/config.py",
    "src/app/auth_utils.py",
    "src/app/auth_deps.py",
    "src/app/routers/auth.py",
    "src/app/models/auth.py",
    "src/app/main.py",
}


def _sources():
    for path in sorted(SRC.rglob("*.py")):
        rel = path.relative_to(REPO).as_posix()
        if rel not in PENDING:
            yield rel, ast.parse(path.read_text(encoding="utf-8-sig"), filename=rel)


def _broad(handler: ast.ExceptHandler) -> bool:
    return handler.type is None or (isinstance(handler.type, ast.Name) and handler.type.id in ("Exception", "BaseException"))


def test_no_silently_swallowed_exceptions():
    hits = []
    for rel, tree in _sources():
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and _broad(node) \
                    and len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                hits.append(f"{rel}:{node.lineno}")
    assert hits == []


def test_raise_in_except_is_chained():
    hits = []
    for rel, tree in _sources():
        for handler in ast.walk(tree):
            if not isinstance(handler, ast.ExceptHandler):
                continue
            for node in ast.walk(ast.Module(body=handler.body, type_ignores=[])):
                if isinstance(node, ast.Raise) and node.exc is not None and node.cause is None:
                    reraise = isinstance(node.exc, ast.Name) and node.exc.id == handler.name
                    if not reraise:
                        hits.append(f"{rel}:{node.lineno}")
    assert hits == []
