"""Kern des Updaters.

- Einstellungen (Modus aus / pruefen / automatisch, beim Start pruefen, Vorabversionen)
- Abfrage der Releases im offiziellen Repository (fest eingetragen, nicht konfigurierbar)
- Paket herunterladen, Ed25519-Signatur pruefen, sicher entpacken, als "pending" bereitlegen
- Sicherung der Nutzerdaten vor dem Update

Ein Release ist nur installierbar, wenn es die Dateien great-<version>.zip und
great-<version>.zip.sig enthaelt und die Signatur zum eingebauten oeffentlichen Schluessel passt.
"""
from __future__ import annotations

import base64
import io
import json
import re
import shutil
import sqlite3
import sys
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.logging_config import get_logger
from app.version import __version__

log = get_logger(__name__)

REPOSITORY = "TestGuru-DE/GreaT"
RELEASES_URL = f"https://api.github.com/repos/{REPOSITORY}/releases"
ROOT = Path(__file__).resolve().parents[3]
UPDATES_DIR = ROOT / "updates"
BACKUPS_DIR = ROOT / "backups"
PUBLIC_KEY_FILE = Path(__file__).with_name("release_public_key.txt")
MAX_PACKAGE_BYTES = 200 * 1024 * 1024
SETTINGS_KEY = "update_settings"
STATUS_KEY = "update_status"
MODES = ("off", "check", "auto")
DEFAULT_SETTINGS = {"mode": "check", "check_on_start": True, "allow_prerelease": False}


# ---------------------------------------------------------------------------
# Versionen
# ---------------------------------------------------------------------------

_VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")


def parse_version(text: str) -> Optional[tuple]:
    """'v1.12.0-rc1' -> (1, 12, 0, (0, 'rc1')); stabile Versionen ordnen nach Vorabversionen."""
    m = _VERSION_RE.match(text.strip())
    if not m:
        return None
    pre = m.group(4)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), (1, "") if pre is None else (0, pre))


def is_newer(candidate: str, current: str = __version__) -> bool:
    a, b = parse_version(candidate), parse_version(current)
    return a is not None and b is not None and a > b


# ---------------------------------------------------------------------------
# Einstellungen und Status (in app_state)
# ---------------------------------------------------------------------------

def _state_get(db: Session, key: str) -> Optional[dict]:
    from app.models import AppState
    row = db.get(AppState, key)
    return json.loads(row.value) if row and row.value else None


def _state_set(db: Session, key: str, value: dict) -> None:
    from app.models import AppState
    row = db.get(AppState, key)
    text = json.dumps(value, ensure_ascii=False)
    if row is None:
        db.add(AppState(key=key, value=text))
    else:
        row.value = text
    db.commit()


def get_settings(db: Session) -> dict:
    return {**DEFAULT_SETTINGS, **(_state_get(db, SETTINGS_KEY) or {})}


def save_settings(db: Session, mode: str, check_on_start: bool, allow_prerelease: bool) -> dict:
    if mode not in MODES:
        raise ValueError(f"Unbekannter Modus: {mode}")
    settings = {"mode": mode, "check_on_start": bool(check_on_start), "allow_prerelease": bool(allow_prerelease)}
    _state_set(db, SETTINGS_KEY, settings)
    return settings


def get_status(db: Session) -> dict:
    return _state_get(db, STATUS_KEY) or {}


def _save_status(db: Session, **values: Any) -> dict:
    status = {**get_status(db), **values}
    _state_set(db, STATUS_KEY, status)
    return status


# ---------------------------------------------------------------------------
# Installationsart
# ---------------------------------------------------------------------------

def install_kind(root: Path = ROOT) -> str:
    """'git' (Git-Klon: nur Hinweis), 'frozen' (EXE: nicht unterstuetzt) oder 'package'."""
    if getattr(sys, "frozen", False):
        return "frozen"
    if (root / ".git").exists():
        return "git"
    return "package"


def public_key_bytes() -> Optional[bytes]:
    try:
        text = PUBLIC_KEY_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    return base64.b64decode(lines[0]) if lines else None


# ---------------------------------------------------------------------------
# Releases abfragen
# ---------------------------------------------------------------------------

@dataclass
class ReleaseInfo:
    version: str
    name: str
    notes: str
    published_at: str
    prerelease: bool
    html_url: str
    package_url: Optional[str] = None
    signature_url: Optional[str] = None
    installable_reason: Optional[str] = None
    extra: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "version": self.version, "name": self.name, "notes": self.notes, "published_at": self.published_at,
            "prerelease": self.prerelease, "url": self.html_url,
            "installable": self.installable_reason is None, "not_installable_reason": self.installable_reason,
        }


def _fetch_releases() -> list[dict]:
    import httpx
    resp = httpx.get(RELEASES_URL, params={"per_page": 30}, timeout=15.0,
                     headers={"Accept": "application/vnd.github+json", "User-Agent": "GREAT-Updater"})
    resp.raise_for_status()
    return resp.json()


def latest_release(allow_prerelease: bool, releases: Optional[list[dict]] = None) -> Optional[ReleaseInfo]:
    """Neuestes passendes Release (Entwuerfe nie, Vorabversionen nur wenn erlaubt)."""
    candidates = []
    for rel in (releases if releases is not None else _fetch_releases()):
        if rel.get("draft") or (rel.get("prerelease") and not allow_prerelease):
            continue
        version = (rel.get("tag_name") or "").lstrip("v")
        parsed = parse_version(version)
        if parsed is None:
            continue
        candidates.append((parsed, version, rel))
    if not candidates:
        return None
    _, version, rel = max(candidates, key=lambda item: item[0])
    assets = {a.get("name"): a.get("browser_download_url") for a in rel.get("assets", [])}
    info = ReleaseInfo(
        version=version, name=rel.get("name") or f"v{version}", notes=rel.get("body") or "",
        published_at=rel.get("published_at") or "", prerelease=bool(rel.get("prerelease")),
        html_url=rel.get("html_url") or "",
        package_url=assets.get(f"great-{version}.zip"), signature_url=assets.get(f"great-{version}.zip.sig"),
    )
    if not info.package_url or not info.signature_url:
        info.installable_reason = "no_signed_package"
    return info


def check_for_update(db: Session, releases: Optional[list[dict]] = None) -> dict:
    """Prueft auf ein neueres Release und speichert das Ergebnis im Status."""
    settings = get_settings(db)
    now = datetime.now(timezone.utc).isoformat()
    try:
        release = latest_release(settings["allow_prerelease"], releases)
    except Exception as exc:  # noqa: BLE001 - Netzwerkfehler duerfen nichts blockieren
        log.warning("update_check_failed", error=str(exc))
        return _save_status(db, last_check=now, error=str(exc))
    available = release is not None and is_newer(release.version)
    return _save_status(
        db, last_check=now, error=None, current_version=__version__,
        latest=release.as_dict() if release else None, update_available=available,
    )


# ---------------------------------------------------------------------------
# Signatur, Download, Bereitlegen
# ---------------------------------------------------------------------------

def verify_signature(package: bytes, signature_b64: str, public_key: Optional[bytes] = None) -> bool:
    """Ed25519-Signatur (Base64) ueber die Paketdatei pruefen."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    key = public_key if public_key is not None else public_key_bytes()
    if not key:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(signature_b64.strip()), package)
        return True
    except (InvalidSignature, ValueError):
        return False


def _download(url: str) -> bytes:
    import httpx
    with httpx.stream("GET", url, timeout=60.0, follow_redirects=True,
                      headers={"User-Agent": "GREAT-Updater"}) as resp:
        resp.raise_for_status()
        buf = io.BytesIO()
        for chunk in resp.iter_bytes():
            buf.write(chunk)
            if buf.tell() > MAX_PACKAGE_BYTES:
                raise ValueError("Update-Paket ist zu gross")
        return buf.getvalue()


def extract_package(package: bytes, target: Path, expected_version: str) -> list[str]:
    """Paket sicher entpacken (keine absoluten Pfade, kein '..', keine geschuetzten Dateien)."""
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        from apply_update import MANIFEST, is_protected
    finally:
        sys.path.pop(0)
    with zipfile.ZipFile(io.BytesIO(package)) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        if MANIFEST not in names:
            raise ValueError("Paket ohne Dateiliste")
        manifest = [line.strip() for line in zf.read(MANIFEST).decode("utf-8").splitlines()
                    if line.strip() and not line.startswith("#")]
        if set(manifest) != set(names):
            raise ValueError("Dateiliste passt nicht zum Paketinhalt")
        version_file = zf.read("src/app/version.py").decode("utf-8") if "src/app/version.py" in names else ""
        if f'"{expected_version}"' not in version_file:
            raise ValueError("Versionsnummer im Paket passt nicht zum Release")
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        for name in names:
            path = Path(name)
            if path.is_absolute() or ".." in path.parts or is_protected(name):
                raise ValueError(f"Unzulaessiger Pfad im Paket: {name}")
            dest = (target / name).resolve()
            if target.resolve() not in dest.parents:
                raise ValueError(f"Unzulaessiger Pfad im Paket: {name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(zf.read(name))
    return manifest


def _restrict_to_owner(path: Path) -> None:
    """Sicherungen vor Updates sind unverschluesselt: nur fuer den Besitzer lesbar (POSIX).

    Unter Windows erben die Dateien die Rechte des Programmordners.
    """
    try:
        path.chmod(0o600)
    except OSError as exc:  # pragma: no cover - Dateisystem ohne Rechteverwaltung
        log.warning("update_backup_chmod_failed", file=path.name, error=type(exc).__name__)


def create_backup(db: Session) -> dict:
    """Sicherung vor dem Update: Daten als JSON-Sicherung, bei SQLite zusaetzlich die Datenbankdatei."""
    from app.database import engine
    from app.routers.api_backup import build_backup_zip

    stamp = datetime.now().astimezone().strftime("%Y-%m-%d_%H-%M-%S")  # lokale Zeit im Dateinamen
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    files = []
    json_path = BACKUPS_DIR / f"vor-update_{stamp}.zip"
    json_path.write_bytes(build_backup_zip(db)[0])
    _restrict_to_owner(json_path)
    files.append(json_path.name)
    # Kopie der SQLite-Datei ueber die Verbindung, die die App tatsaechlich nutzt (nicht ueber einen
    # Pfad aus der Konfiguration: so wird keine andere Datenbankdatei geoeffnet oder veraendert).
    if engine.url.get_backend_name() == "sqlite" and engine.url.database not in (None, "", ":memory:"):
        target = BACKUPS_DIR / f"vor-update_{stamp}.db"
        raw = engine.raw_connection()
        try:
            destination = sqlite3.connect(target)
            try:
                raw.driver_connection.backup(destination)
            finally:
                destination.close()
        finally:
            raw.close()
        _restrict_to_owner(target)
        files.append(target.name)
    log.info("update_backup_created", files=files)
    return {"folder": str(BACKUPS_DIR), "files": files}


def prepare_update(db: Session, backup: bool, releases: Optional[list[dict]] = None,
                   downloader=None) -> dict:
    """Laedt das neueste Release, prueft die Signatur und legt es fuer den naechsten Start bereit."""
    kind = install_kind()
    if kind != "package":
        raise UpdateError("install_kind_" + kind)
    if public_key_bytes() is None:
        raise UpdateError("no_public_key")
    settings = get_settings(db)
    release = latest_release(settings["allow_prerelease"], releases)
    if release is None or not is_newer(release.version):
        raise UpdateError("no_update")
    if release.installable_reason:
        raise UpdateError(release.installable_reason)
    fetch = downloader or _download
    package = fetch(release.package_url)
    signature = fetch(release.signature_url).decode("utf-8")
    if not verify_signature(package, signature):
        raise UpdateError("bad_signature")
    backup_info = create_backup(db) if backup else None
    staging = UPDATES_DIR / "staging" / release.version
    extract_package(package, staging, release.version)
    (UPDATES_DIR / "pending.json").write_text(json.dumps({
        "version": release.version, "staging_dir": str(staging), "previous_version": __version__,
        "created_at": datetime.now(timezone.utc).isoformat(), "backup": backup_info,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("update_prepared", version=release.version, backup=bool(backup_info))
    return _save_status(db, pending_version=release.version, backup=backup_info)


def pending_update() -> Optional[dict]:
    path = UPDATES_DIR / "pending.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def last_update_result() -> Optional[dict]:
    path = UPDATES_DIR / "last-update.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


class UpdateError(Exception):
    """Update nicht moeglich; args[0] ist ein Code fuer die Oberflaeche."""


def startup_check(session_factory) -> None:
    """Beim Start (im Hintergrund): pruefen und im Automatikmodus mit Sicherung bereitlegen."""
    db = session_factory()
    try:
        settings = get_settings(db)
        if settings["mode"] == "off" or not settings["check_on_start"]:
            return
        status = check_for_update(db)
        if settings["mode"] == "auto" and status.get("update_available") and pending_update() is None:
            try:
                prepare_update(db, backup=True)
                log.info("update_auto_prepared", version=status["latest"]["version"])
            except UpdateError as exc:
                _save_status(db, auto_error=str(exc.args[0]))
    except Exception as exc:  # noqa: BLE001 - der Start darf nie am Updater scheitern
        log.warning("update_startup_check_failed", error=str(exc))
    finally:
        db.close()
