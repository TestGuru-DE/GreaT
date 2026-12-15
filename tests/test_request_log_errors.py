"""Unbehandelte Fehler: Logging-Middleware gibt sie an den globalen Handler weiter.

Der globale Handler protokolliert mit Stacktrace (log.exception) und liefert JSON 500.
"""
from fastapi import APIRouter
from fastapi.testclient import TestClient


class _Recorder:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        def _record(event, **kw):
            self.calls.append((name, event))
        return _record


def test_unhandled_exception_reaches_global_handler(monkeypatch):
    import app.main as main
    router = APIRouter()

    @router.get("/api/__test_unhandled_error")
    def _boom():
        raise RuntimeError("kaputt")

    before = list(main.app.router.routes)
    main.app.include_router(router)
    rec = _Recorder()
    monkeypatch.setattr(main, "log", rec)
    try:
        client = TestClient(main.app, raise_server_exceptions=False)
        r = client.get("/api/__test_unhandled_error")
    finally:
        main.app.router.routes[:] = before  # Testroute nicht in anderen Tests sichtbar
    assert r.status_code == 500
    assert r.json() == {"detail": "Interner Serverfehler", "code": "internal_error"}
    assert ("exception", "unhandled_exception") in rec.calls
