"""G.R.E.A.T.-Backend.

Das Paket wird ausschliesslich unter dem Namen ``app`` geladen (``uvicorn app.main:app --app-dir src``).
Unter einem zweiten Namen (``src.app``) entstuenden alle Module doppelt, mit getrennten Zustaenden
(z. B. Sperrliste abgemeldeter Tokens, Rate-Limits).
"""
if __name__ != "app":
    raise ImportError(
        "G.R.E.A.T. bitte als Paket 'app' starten: "
        "python -m uvicorn app.main:app --app-dir src  (nicht src.app.main:app)"
    )
