"""JWT-Token-Hilfsfunktionen fuer EPIC-18.

REQ-4001: Token-Erzeugung und -Validierung
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
import secrets
import jwt  # PyJWT

from .config import (
    JWT_SECRET_KEY,
    JWT_REFRESH_SECRET_KEY,
    JWT_ALGORITHM,
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_REFRESH_TOKEN_EXPIRE_DAYS,
)


def create_access_token(user_id: int, username: str, role: str, token_version: int = 0) -> str:
    """Create JWT access token.

    Args:
        user_id: Database ID of the user
        username: Username for identification
        role: User role (admin, editor, viewer)
        token_version: B-06 Token version for session invalidation

    Returns:
        Encoded JWT string
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": expire,
        "type": "access",
        "jti": secrets.token_urlsafe(16),  # B2: Eindeutige Token-ID fuer Rotation
        "tv": token_version,  # B-06: Token version for session invalidation
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    """Create JWT refresh token.

    Args:
        user_id: Database ID of the user

    Returns:
        Encoded JWT string
    """
    expire = datetime.now(timezone.utc) + timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "type": "refresh",
        "jti": secrets.token_urlsafe(16),  # B2: Eindeutige Token-ID fuer Rotation
    }
    return jwt.encode(payload, JWT_REFRESH_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate JWT access token.

    Uses only the access token secret key.

    Args:
        token: JWT token string

    Returns:
        Decoded payload dict

    Raises:
        jwt.ExpiredSignatureError: If token has expired
        jwt.InvalidTokenError: If token is invalid or tampered
    """
    if not token:
        raise jwt.InvalidTokenError("Empty token")
    return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])


def decode_refresh_token(token: str) -> dict:
    """Decode and validate JWT refresh token.

    Uses only the refresh token secret key.

    Args:
        token: JWT token string

    Returns:
        Decoded payload dict

    Raises:
        jwt.ExpiredSignatureError: If token has expired
        jwt.InvalidTokenError: If token is invalid or tampered
    """
    if not token:
        raise jwt.InvalidTokenError("Empty token")
    return jwt.decode(token, JWT_REFRESH_SECRET_KEY, algorithms=[JWT_ALGORITHM])


def hash_refresh_token(token: str) -> str:
    """Refresh-Tokens werden nur als SHA-256 gespeichert."""
    import hashlib
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Anmeldung: Herkunft und gleichmaessige Laufzeit
# ---------------------------------------------------------------------------

_FORWARD_HEADERS = ("x-forwarded-for", "forwarded", "x-real-ip")


def _ip_in(host, networks) -> bool:
    import ipaddress
    try:
        ip = ipaddress.ip_address(str(host).split("%")[0].strip("[]"))
    except ValueError:
        return False
    for net in networks:
        try:
            if ip in ipaddress.ip_network(net, strict=False):
                return True
        except ValueError:
            continue
    return False


def _from_trusted_proxy(request) -> bool:
    from . import config
    peer = request.client.host if request.client else ""
    return config.GREAT_TRUST_PROXY_HEADERS and _ip_in(peer, config.GREAT_TRUSTED_PROXIES)


def client_ip(request) -> str:
    """Adresse des Clients. X-Forwarded-For zaehlt nur, wenn die Anfrage von einem vertrauenswuerdigen Proxy kommt;
    dann gilt der rechteste Eintrag, der nicht selbst ein vertrauenswuerdiger Proxy ist (linke Eintraege setzt der Client)."""
    from . import config
    peer = request.client.host if request.client else ""
    if not _from_trusted_proxy(request):
        return peer
    hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
    for hop in reversed(hops):
        if not _ip_in(hop, config.GREAT_TRUSTED_PROXIES):
            return hop
    return hops[0] if hops else peer


def request_is_local(request) -> bool:
    """Anfrage vom eigenen Rechner? Weitergeleitete Anfragen gelten nur als lokal, wenn ein
    vertrauenswuerdiger Proxy eine lokale Herkunft meldet."""
    if not is_local_client(client_ip(request)):
        return False
    if not _from_trusted_proxy(request) and any(h in request.headers for h in _FORWARD_HEADERS):
        return False
    return True


def request_is_https(request) -> bool:
    if getattr(request.url, "scheme", "http") == "https":
        return True
    if _from_trusted_proxy(request):
        proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        return proto == "https"
    return False


def is_local_client(host) -> bool:
    """True fuer Anfragen vom eigenen Rechner (Loopback). Kein IP-Format (z. B. Testclient) gilt als lokal."""
    import ipaddress
    if not host:
        return True
    try:
        return ipaddress.ip_address(str(host).split("%")[0]).is_loopback
    except ValueError:
        return str(host) in ("localhost", "testclient")


_DUMMY_HASH = None


def verify_dummy_password(password: str) -> None:
    """Prueft gegen einen festen Hash, damit unbekannte Benutzernamen gleich lange brauchen wie bekannte."""
    global _DUMMY_HASH
    import argon2
    hasher = argon2.PasswordHasher()
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hasher.hash("great-dummy-password-for-timing")
    try:
        hasher.verify(_DUMMY_HASH, password or "")
    except argon2.exceptions.VerificationError:
        pass
    except argon2.exceptions.InvalidHashError:
        pass



# ---------------------------------------------------------------------------
# Logout: Access-Token bis zum Ablauf sperren (jti). Im Speicher; nach einem Neustart
# gelten die hoechstens 15 Minuten gueltigen Access-Tokens wieder bis zu ihrem Ablauf.
# ---------------------------------------------------------------------------

_REVOKED_JTI: dict = {}  # Zwischenspeicher; massgeblich ist die Tabelle revoked_access_tokens


def revoke_access_token(token: str, db=None) -> None:
    import time
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.InvalidTokenError:
        return
    now = time.time()
    for jti, exp in list(_REVOKED_JTI.items()):
        if exp < now:
            del _REVOKED_JTI[jti]
    jti = payload.get("jti")
    if not jti:
        return
    exp = float(payload.get("exp", now + 900))
    _REVOKED_JTI[jti] = exp
    if db is not None:
        from .models.auth import RevokedAccessToken
        expires = datetime.fromtimestamp(exp, timezone.utc).replace(tzinfo=None)
        db.query(RevokedAccessToken).filter(RevokedAccessToken.expires_at < datetime.now(timezone.utc).replace(tzinfo=None)).delete()
        if db.get(RevokedAccessToken, jti) is None:
            db.add(RevokedAccessToken(jti=jti, expires_at=expires))
        db.commit()


def is_access_token_revoked(payload: dict, db=None) -> bool:
    jti = payload.get("jti")
    if not jti:
        return False
    if jti in _REVOKED_JTI:
        return True
    if db is not None:
        from .models.auth import RevokedAccessToken
        if db.get(RevokedAccessToken, jti) is not None:
            _REVOKED_JTI[jti] = float(payload.get("exp", 0))
            return True
    return False
