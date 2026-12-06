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

Rueckgabe: 0 = nichts zu tun oder erfolgreich, 1 = Update fehlgeschlagen (alter Stand wiederhergestellt).
"""
from __future__ import annotations

import fnmatch
import json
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


def _log(message: str) -> None:
    print(f"[Update] {message}", flush=True)


def apply(root: Path | None = None) -> int:
    global ROOT, UPDATES, PENDING
    if root is not None:
        ROOT, UPDATES, PENDING = root, root / "updates", root / "updates" / "pending.json"
    if not PENDING.is_file():
        return 0
    pending = json.loads(PENDING.read_text(encoding="utf-8"))
    version = pending["version"]
    staged = Path(pending["staging_dir"])
    if not staged.is_absolute():
        staged = ROOT / staged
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
    old_version = pending.get("previous_version", "unbekannt")
    backup_dir = UPDATES / "previous" / old_version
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
