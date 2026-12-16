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


def host_name(host_header: str) -> str:
    """Host-Name ohne Port, klein geschrieben; IPv6 ohne Klammern."""
    h = (host_header or "").strip().lower()
    if h.startswith("["):
        return h[1:h.index("]")] if "]" in h else h
    if h.count(":") == 1:
        return h.split(":", 1)[0]
    return h


def host_allowed(host_header: str, allowed_hosts: Iterable[str]) -> bool:
    allowed = list(allowed_hosts)
    return "*" in allowed or host_name(host_header) in allowed


def _forwarded_host(request: Request) -> Optional[str]:
    """X-Forwarded-Host nur von einem vertrauenswuerdigen Proxy."""
    from ..auth_utils import _from_trusted_proxy
    value = request.headers.get("x-forwarded-host")
    if value and _from_trusted_proxy(request):
        return value.split(",")[0].strip().lower()
    return None


def origin_allowed(request: Request, allowed_origins: Iterable[str]) -> bool:
    origin = request.headers.get("origin")
    source = origin if origin else request.headers.get("referer")
    if source is None:
        return True  # kein Browser-Kontext (Skript, Test-Client)
    netloc = _netloc(source)
    if not netloc or netloc == "null":
        return False  # z. B. Origin "null" aus Sandbox oder Datei
    own = {request.headers.get("host", "").lower()}
    forwarded = _forwarded_host(request)
    if forwarded:
        own.add(forwarded)
    own |= {(_netloc(o) or "") for o in allowed_origins}
    return netloc in own


def install(app, allowed_origins: Iterable[str]) -> None:
    allowed = list(allowed_origins)

    @app.middleware("http")
    async def csrf_and_security_headers(request: Request, call_next):
        from .. import config
        from ..auth_utils import request_is_https
        # Nur bekannte Host-Namen (Schutz vor DNS-Rebinding)
        forwarded = _forwarded_host(request)
        if not host_allowed(request.headers.get("host", ""), config.GREAT_ALLOWED_HOSTS) or (
                forwarded and not host_allowed(forwarded, config.GREAT_ALLOWED_HOSTS)):
            return _with_headers(request, JSONResponse(status_code=400, content={
                "detail": "Unbekannter Host-Name", "code": "invalid_host"}), False)
        if request.method in UNSAFE_METHODS:
            # Ausnahme nur fuer reine API-Token-Anfragen; sobald ein Sitzungs-Cookie mitkommt, wird geprueft
            bearer = request.headers.get("authorization", "").lower().startswith("bearer ")
            cookie_session = "access_token" in request.cookies or "refresh_token" in request.cookies
            if (cookie_session or not bearer) and not origin_allowed(request, allowed):
                return _with_headers(request, JSONResponse(status_code=403, content={
                    "detail": "Anfrage von fremder Herkunft abgewiesen", "code": "csrf_origin_mismatch"}),
                    request_is_https(request))
        response = await call_next(request)
        return _with_headers(request, response, request_is_https(request))


def _with_headers(request: Request, response, https: bool):
    headers = response.headers
    headers.setdefault("X-Content-Type-Options", "nosniff")
    headers.setdefault("X-Frame-Options", "DENY")
    headers.setdefault("Referrer-Policy", "same-origin")
    headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    if not request.url.path.startswith(_NO_CSP_PREFIXES):
        headers.setdefault("Content-Security-Policy", CSP)
    if https:
        headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response
