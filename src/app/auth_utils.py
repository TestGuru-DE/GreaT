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


# Deprecated: tries both secrets – insecure. Use decode_access_token or decode_refresh_token.
def decode_token(token: str) -> dict:
    """Decode and validate JWT token.

    .. deprecated:: Use decode_access_token() or decode_refresh_token() instead.

    Tries access token secret first, then refresh token secret.
    """
    if not token:
        raise jwt.InvalidTokenError("Empty token")

    # Try access token first
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        # Re-raise expired signature so caller can distinguish
        raise
    except jwt.InvalidTokenError:
        pass

    # Then try refresh token
    try:
        return jwt.decode(token, JWT_REFRESH_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        # Re-raise expired signature so caller can distinguish
        raise
    except jwt.InvalidTokenError as e:
        raise jwt.InvalidTokenError(f"Invalid token: {e}")


# ---------------------------------------------------------------------------
# Anmeldung: Herkunft und gleichmaessige Laufzeit
# ---------------------------------------------------------------------------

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

_REVOKED_JTI: dict = {}


def revoke_access_token(token: str) -> None:
    import time
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.InvalidTokenError:
        return
    now = time.time()
    for jti, exp in list(_REVOKED_JTI.items()):
        if exp < now:
            del _REVOKED_JTI[jti]
    if payload.get("jti"):
        _REVOKED_JTI[payload["jti"]] = float(payload.get("exp", now + 900))


def is_access_token_revoked(payload: dict) -> bool:
    return bool(payload.get("jti")) and payload["jti"] in _REVOKED_JTI
