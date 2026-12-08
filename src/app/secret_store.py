"""Verschluesselung von Geheimnissen in der Datenbank (z. B. API-Keys der KI-Anbieter).

Schluessel: Umgebungsvariable GREAT_SECRET_KEY (Fernet-Schluessel, urlsafe Base64, 32 Byte)
oder die Datei ``great_secret.key`` neben der Datenbank, die beim ersten Bedarf angelegt wird.
Ohne den Schluessel sind die gespeicherten Geheimnisse nicht lesbar; sie werden deshalb auch
nicht in die Datensicherung uebernommen.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

KEY_FILE_NAME = "great_secret.key"


class SecretUnavailable(Exception):
    """Ein gespeichertes Geheimnis kann mit dem aktuellen Schluessel nicht entschluesselt werden."""


def _key_file() -> Path:
    from . import config
    return Path(config._jwt_secrets_dir) / KEY_FILE_NAME


def _load_key() -> bytes:
    env = os.getenv("GREAT_SECRET_KEY")
    if env:
        return env.encode("ascii")
    path = _key_file()
    if path.exists():
        return path.read_bytes().strip()
    key = Fernet.generate_key()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(key)
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return key


def _fernet() -> Fernet:
    return Fernet(_load_key())


def encrypt(plain: str) -> str:
    return _fernet().encrypt(plain.encode("utf-8")).decode("ascii")


def decrypt(token: Optional[str]) -> Optional[str]:
    if not token:
        return None
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise SecretUnavailable() from exc


def hint(plain: str) -> str:
    """Kurzer Wiedererkennungs-Hinweis, z. B. "…abcd" (nie mehr als 4 Zeichen des Geheimnisses)."""
    tail = plain.strip()[-4:] if len(plain.strip()) >= 12 else ""
    return f"…{tail}" if tail else "…"
