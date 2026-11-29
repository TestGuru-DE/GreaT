"""Vertrag Frontend <-> Backend: Jeder API-Aufruf im Frontend-Client muss eine passende Server-Route haben.

Hintergrund: Der Client rief zum Loeschen eines Projekts DELETE /api/projects/{id}/force auf,
den der Server nie angeboten hat (404, Projekt blieb bestehen). Dieser Test gleicht Methode und
Pfad aller Aufrufe in frontend/src/api/*.ts mit den registrierten FastAPI-Routen ab.
"""
import re
from pathlib import Path

import pytest
from starlette.routing import Route

from app.main import app

API_DIR = Path(__file__).resolve().parent.parent / "frontend" / "src" / "api"
CALL = re.compile(r"\b(api|authClient)\.(get|post|put|patch|delete)\s*(?:<[^()]*?>)?\s*\(", re.S)
BASES = {"api": "/api", "authClient": "/auth"}


def _first_argument(src: str, start: int) -> str:
    """Text des ersten Arguments ab start (Klammer-/String-Tiefe beachtet)."""
    depth, i, quote = 0, start, None
    while i < len(src):
        ch = src[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            elif quote == "`" and src.startswith("${", i):
                end = src.index("}", i)
                i = end + 1
                continue
        elif ch in "\"'`":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth == 0:
                return src[start:i]
            depth -= 1
        elif ch == "," and depth == 0:
            return src[start:i]
        i += 1
    raise ValueError("Argumentende nicht gefunden")


def _path_pattern(expr: str) -> str | None:
    """Pfadausdruck (String-Verkettung oder Template) in ein Muster mit {} fuer Variablen wandeln.

    None, wenn der Pfad nicht statisch bestimmbar ist (z. B. reine Variable)."""
    expr = expr.strip()
    if expr.startswith("`"):
        body = expr[1:-1]
        return re.sub(r"\$\{[^}]*\}", "{}", body)
    parts = [p.strip() for p in re.split(r"\s\+\s", expr)]
    out = []
    for p in parts:
        m = re.fullmatch(r"([\"'])(.*)\1", p, re.S)
        out.append(m.group(2) if m else "{}")
    pattern = "".join(out)
    return pattern if pattern.startswith("/") else None


def _client_calls():
    calls = []
    for f in sorted(API_DIR.glob("*.ts")):
        if f.name.endswith(".test.ts"):
            continue
        src = f.read_text(encoding="utf-8")
        for m in CALL.finditer(src):
            pattern = _path_pattern(_first_argument(src, m.end()))
            if pattern is None:
                continue
            path = BASES[m.group(1)] + pattern.split("?")[0]
            calls.append((f.name, m.group(2).upper(), path))
    return calls


def _route_regexes():
    routes = []
    for r in app.routes:
        if isinstance(r, Route) and r.methods:
            rx = "^" + re.sub(r"\{[^}]+\}", "[^/]+", r.path) + "$"
            routes.append((re.compile(rx), r.methods))
    return routes


CALLS = _client_calls()


def test_client_calls_found():
    # Sicherstellen, dass der Parser die Aufrufe ueberhaupt erkennt
    assert len(CALLS) > 60


@pytest.mark.parametrize("source,method,path", CALLS, ids=[f"{m} {p}" for _, m, p in CALLS])
def test_client_call_has_server_route(source, method, path):
    probe = path.replace("{}", "1")
    # FastAPI leitet "/pfad" per 307 (Methode bleibt erhalten) auf "/pfad/" weiter
    probes = {probe, probe.rstrip("/") + "/"} if app.router.redirect_slashes else {probe}
    matches = [methods for rx, methods in _route_regexes() if any(rx.match(x) for x in probes)]
    assert matches, f"{source}: keine Server-Route fuer {path}"
    assert any(method in m for m in matches), f"{source}: Route {path} kennt {method} nicht"
