"""G.R.E.A.T.-Backend.

Das Paket heisst ``app`` (Start: ``python -m uvicorn app.main:app --app-dir src``).

Aeltere Startskripte (bis 2.4.0) starten ``src.app.main:app``. Damit ein automatisches Update
aus solchen Versionen weiter startet, wird ``src.app`` auf das Paket ``app`` umgeleitet: Jedes
Modul ``src.app.x`` ist dasselbe Objekt wie ``app.x``. So entstehen keine doppelten Module mit
getrennten Zustaenden (z. B. Sperrliste abgemeldeter Tokens, Rate-Limits).
"""
if __name__ == "src.app":
    import importlib
    import importlib.abc
    import importlib.util
    import os
    import sys

    _SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _SRC not in sys.path:
        sys.path.insert(0, _SRC)

    class _AliasToApp(importlib.abc.MetaPathFinder, importlib.abc.Loader):
        """Leitet ``src.app.<modul>`` auf ``app.<modul>`` um."""

        _PREFIX = "src.app."

        def find_spec(self, fullname, path=None, target=None):
            if fullname.startswith(self._PREFIX):
                return importlib.util.spec_from_loader(fullname, self)
            return None

        def create_module(self, spec):
            return importlib.import_module("app." + spec.name[len(self._PREFIX):])

        def exec_module(self, module):
            pass  # bereits als app.<modul> geladen

    if not any(isinstance(f, _AliasToApp) for f in sys.meta_path):
        sys.meta_path.insert(0, _AliasToApp())
    sys.modules[__name__] = importlib.import_module("app")
