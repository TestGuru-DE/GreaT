"""Spielt ein bereitgelegtes Update ein (wird von Start.bat / start.sh VOR dem Serverstart aufgerufen).

Nur Standardbibliothek: Das Skript muss auch laufen, bevor die Python-Pakete aktualisiert sind.

Ablauf
1. Ohne updates/pending.json passiert nichts.
2. Die bisherigen Programmdateien werden nach updates/previous/<alte Version>/ kopiert.
3. Die Dateien des neuen Release werden eingespielt. Nutzerdaten (Datenbanken, Sitzungsschluessel,
   .env, Sicherungen, updates/ usw.) werden NIE angefasst – siehe PROTECTED.
4. Dateien, die laut alter Dateiliste (RELEASE_MANIFEST.txt) zur alten Version gehoerten und im neuen
   Release fehlen, werden entfernt. Ohne alte Dateiliste wird nichts geloescht.
5. Bei einem Fehler wird der alte Stand aus updates/previous/ wiederhergestellt.

Die Angaben aus pending.json werden nicht ungeprueft verwendet: Die Versionsnummer muss gueltig und
neuer als die installierte sein, die Quelle ist immer updates/staging/<Version>/, und der Ordner der
Sicherung richtet sich nach der installierten Version (src/app/version.py).

Rueckgabe: 0 = nichts zu tun oder erfolgreich, 1 = Update fehlgeschlagen (alter Stand wiederhergestellt).
"""
from __future__ import annotations

import fnmatch
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPDATES = ROOT / "updates"
PENDING = UPDATES / "pending.json"
MANIFEST = "RELEASE_MANIFEST.txt"

# Nutzerdaten und lokale Arbeitsdateien: werden nie ueberschrieben, kopiert oder geloescht.
PROTECTED_DIRS = (
    ".git/", "backups/", "updates/", ".great-start/", "node_modules/", "frontend/node_modules/",
    "frontend/dist/", ".venv/", "venv/", "logs/", ".great/",
)
PROTECTED_FILES = (
    "*.db", "*.db-wal", "*.db-shm", "*.db-journal", "*.sqlite", "*.sqlite3",
    "jwt_secrets.json", "great_secret.key", ".env", ".env.*",
)


def is_protected(relative: str) -> bool:
    """True fuer Pfade (mit / getrennt), die zu den Nutzerdaten gehoeren."""
    rel = relative.replace("\\", "/").lstrip("/")
    if rel == ".env.example":
        return False
    if any(rel == d.rstrip("/") or rel.startswith(d) for d in PROTECTED_DIRS):
        return True
    name = rel.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(name, pattern) for pattern in PROTECTED_FILES)


def _read_manifest(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]


def _safe_target(relative: str) -> Path:
    target = (ROOT / relative).resolve()
    if ROOT.resolve() not in target.parents:
        raise ValueError(f"Pfad ausserhalb der Installation: {relative}")
    return target


_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z][0-9A-Za-z.-]{0,30}))?$")


def _version_key(text) -> tuple | None:
    """'2.4.1' -> (2, 4, 1, (1, '')); Vorabversionen ordnen vor der stabilen Version. Ungueltig -> None."""
    if not isinstance(text, str):
        return None
    m = _VERSION_RE.match(text)
    if not m or ".." in text:
        return None
    pre = m.group(4)
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), (1, "") if pre is None else (0, pre)


def _installed_version() -> str:
    """Installierte Version aus src/app/version.py (nicht aus pending.json)."""
    path = ROOT / "src" / "app" / "version.py"
    m = re.search(r'__version__\s*=\s*"([^"]+)"', path.read_text(encoding="utf-8")) if path.is_file() else None
    return m.group(1) if m and _version_key(m.group(1)) else "unbekannt"


def _reject(message: str) -> int:
    _log(f"{message} - Update abgebrochen.")
    PENDING.unlink()
    return 1


def _log(message: str) -> None:
    print(f"[Update] {message}", flush=True)


def apply(root: Path | None = None) -> int:
    global ROOT, UPDATES, PENDING
    if root is not None:
        ROOT, UPDATES, PENDING = root, root / "updates", root / "updates" / "pending.json"
    if not PENDING.is_file():
        return 0
    try:
        pending = json.loads(PENDING.read_text(encoding="utf-8"))
    except ValueError:
        return _reject("pending.json ist nicht lesbar")
    version = pending.get("version") if isinstance(pending, dict) else None
    new_key = _version_key(version)
    if new_key is None:
        return _reject("Ungueltige Versionsnummer in pending.json")
    old_version = _installed_version()
    old_key = _version_key(old_version)
    if old_key is not None and new_key <= old_key:
        return _reject(f"Version {version} ist nicht neuer als die installierte Version {old_version}")
    # Quelle immer unter updates/staging/<Version>/ (eine abweichende Angabe wird abgelehnt)
    staged = UPDATES / "staging" / version
    declared = pending.get("staging_dir")
    if declared:
        declared_path = Path(declared) if Path(declared).is_absolute() else ROOT / declared
        if declared_path.resolve() != staged.resolve():
            return _reject("Unerwarteter Ablageort des Updates")
    if (ROOT / ".git").exists():
        _log("Installation ist ein Git-Klon; Update wird nicht eingespielt. Bitte 'git pull' verwenden.")
        PENDING.unlink()
        return 0

    new_files = _read_manifest(staged / MANIFEST)
    if not new_files:
        _log("Bereitgelegtes Update ohne Dateiliste – abgebrochen.")
        PENDING.unlink()
        return 1
    old_files = _read_manifest(ROOT / MANIFEST)
    backup_dir = UPDATES / "previous" / old_version
    if (UPDATES / "previous").resolve() not in backup_dir.resolve().parents:
        return _reject("Unzulaessiger Ordner fuer die Sicherung")
    _log(f"Spiele Version {version} ein (bisher {old_version})...")

    touched = sorted({f for f in set(old_files) | set(new_files) if not is_protected(f)})
    created: list[str] = []
    try:
        if backup_dir.exists():
            shutil.rmtree(backup_dir)
        for rel in touched:
            src = _safe_target(rel)
            if src.is_file():
                dst = backup_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        for rel in new_files:
            if is_protected(rel):
                raise ValueError(f"Release enthaelt geschuetzte Datei: {rel}")
            target = _safe_target(rel)
            if not target.exists():
                created.append(rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged / rel, target)
        for rel in sorted(set(old_files) - set(new_files)):
            if not is_protected(rel):
                target = _safe_target(rel)
                if target.is_file():
                    target.unlink()
    except Exception as exc:  # noqa: BLE001 - jeder Fehler fuehrt zum Zurueckrollen
        _log(f"Fehler: {exc}. Stelle Version {old_version} wieder her...")
        for rel in created:
            path = ROOT / rel
            if path.is_file():
                path.unlink()
        for path in backup_dir.rglob("*"):
            if path.is_file():
                rel = path.relative_to(backup_dir)
                (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, ROOT / rel)
        _write_result(version, ok=False, message=str(exc))
        PENDING.unlink()
        return 1

    shutil.rmtree(staged, ignore_errors=True)
    PENDING.unlink()
    _write_result(version, ok=True, message=f"Version {version} eingespielt")
    _log(f"Version {version} eingespielt. Sicherung der alten Programmdateien: {backup_dir}")
    return 0


def _write_result(version: str, ok: bool, message: str) -> None:
    UPDATES.mkdir(parents=True, exist_ok=True)
    (UPDATES / "last-update.json").write_text(json.dumps({
        "version": version, "ok": ok, "message": message,
        "at": datetime.now(timezone.utc).isoformat(),
    }, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(apply())
