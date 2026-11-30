"""CSRF-Schutz ueber die Herkunft und Security-Header.

CSRF: Aendernde Anfragen (POST, PUT, PATCH, DELETE) mit Cookie-Anmeldung muessen von der eigenen
Oberflaeche kommen. Geprueft wird der Header Origin (ersatzweise Referer). Ohne beide Header
(z. B. Skripte, curl) wird die Anfrage zugelassen: Browser senden bei seitenuebergreifenden
Anfragen immer Origin. Anfragen mit API-Token (Authorization: Bearer) sind nicht betroffen.

Security-Header: verhindern Einbetten in fremde Seiten (Clickjacking), MIME-Sniffing und das Laden
fremder Skripte (Content-Security-Policy). Die API-Dokumentation (/docs, /redoc) laedt Swagger UI
von einem CDN und erhaelt daher keine CSP.
"""
from __future__ import annotations

from typing import Iterable, Optional
from urllib.parse import urlsplit

from starlette.requests import Request
from starlette.responses import JSONResponse

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
       "frame-ancestors 'none'")
_NO_CSP_PREFIXES = ("/docs", "/redoc")


def _netloc(url: Optional[str]) -> Optional[str]:
    if not url or url == "null":
        return url
    parts = urlsplit(url)
    return parts.netloc.lower() or None


def origin_allowed(request: Request, allowed_origins: Iterable[str], trust_proxy: bool = False) -> bool:
    origin = request.headers.get("origin")
    source = origin if origin else request.headers.get("referer")
    if source is None:
        return True  # kein Browser-Kontext (Skript, Test-Client)
    netloc = _netloc(source)
    if not netloc or netloc == "null":
        return False  # z. B. Origin "null" aus Sandbox oder Datei
    own = {request.headers.get("host", "").lower()}
    if trust_proxy and request.headers.get("x-forwarded-host"):
        own.add(request.headers["x-forwarded-host"].split(",")[0].strip().lower())
    own |= {(_netloc(o) or "") for o in allowed_origins}
    return netloc in own


def install(app, allowed_origins: Iterable[str], trust_proxy: bool = False) -> None:
    allowed = list(allowed_origins)

    @app.middleware("http")
    async def csrf_and_security_headers(request: Request, call_next):
        if request.method in UNSAFE_METHODS:
            bearer = request.headers.get("authorization", "").lower().startswith("bearer ")
            if not bearer and not origin_allowed(request, allowed, trust_proxy):
                return JSONResponse(status_code=403, content={
                    "detail": "Anfrage von fremder Herkunft abgewiesen", "code": "csrf_origin_mismatch"})
        response = await call_next(request)
        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "same-origin")
        headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        if not request.url.path.startswith(_NO_CSP_PREFIXES):
            headers.setdefault("Content-Security-Policy", CSP)
        return response
