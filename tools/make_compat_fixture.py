"""Kompatibilitaets-Fixtures aus einem Release erzeugen.

    python tools/make_compat_fixture.py v2.4.1          # ein Release
    python tools/make_compat_fixture.py --all           # alle Releases ab 1.12.0 (Kompatibilitaetsfenster)

Fuer jedes Release wird der Git-Tag in einen temporaeren Worktree ausgecheckt und dort mit dem
Code GENAU dieses Releases gestartet (leere Datenbank, Beispielprojekte werden angelegt). Danach
erzeugt das Skript ueber die API dieses Releases eine Generierung je Projekt und laedt die Exporte
herunter. Ergebnis unter tests/fixtures/compat/<version>/:

    great.db.gz        Datenbank des Releases (gzip)
    backup.zip         Datensicherung (GET /api/backup)
    model.yaml/.json   Modelldatei eines Projekts (GET /api/v1/projects/<id>/model)
    archive.zip        Projektarchiv (nur Releases mit Archivfunktion)
    manifest.json      Version, Zaehlwerte zum Abgleich, erzeugte Dateien

Die Tests in tests/test_compat_releases.py pruefen damit Datenbank-Upgrade und Import.
Bei jedem Release das neue Release hier ergaenzen (siehe docs/RELEASE_CHECKLISTE.md).
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "compat"
FIRST_SUPPORTED = (1, 12, 0)

_INNER = r'''
import json, os, sys
from pathlib import Path
src, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(src))
import app.main as m
from fastapi.testclient import TestClient
from app.database import SessionLocal
from app.models.auth import User
from app.auth_utils import create_access_token
import app.version as v

manifest = {"version": v.__version__ if hasattr(v, "__version__") else getattr(v, "VERSION", "?"), "files": []}
with TestClient(m.app) as c:
    db = SessionLocal()
    user = db.query(User).filter(User.username == "compat-admin").first()
    if user is None:
        user = User(username="compat-admin", role="admin")
        db.add(user)
    user.is_active = True
    if hasattr(user, "default_password_active"):
        user.default_password_active = False
    user.token_version = 0
    user.set_password("compat-pass-123456")
    db.commit(); db.refresh(user)
    token = create_access_token(user.id, user.username, user.role, user.token_version)
    db.close()
    c.cookies.set("access_token", token)

    projects = c.get("/api/v1/projects").json()
    if isinstance(projects, dict):
        projects = projects.get("items") or projects.get("projects") or []
    gens = 0
    for p in projects:
        r = c.post(f"/api/v1/projects/{p['id']}/generate", json={"strategy": "pairwise"})
        if r.status_code < 300:
            gens += 1
    manifest["projects"] = len(projects)
    manifest["generations_created"] = gens

    r = c.get("/api/backup")
    if r.status_code == 200:
        (out / "backup.zip").write_bytes(r.content); manifest["files"].append("backup.zip")
    else:
        manifest["backup_error"] = r.status_code
    # Modelldatei: erstes Projekt, das sich exportieren laesst (aeltere Releases scheitern an
    # Sonderzeichen im Dateinamen des Downloads)
    for p in projects:
        r = c.get(f"/api/v1/projects/{p['id']}/model", params={"format": "yaml"})
        if r.status_code != 200:
            manifest.setdefault("model_skipped", []).append([p["name"], r.status_code])
            continue
        manifest["model_project"] = p["name"]
        (out / "model.yaml").write_bytes(r.content); manifest["files"].append("model.yaml")
        r = c.get(f"/api/v1/projects/{p['id']}/model", params={"format": "json"})
        if r.status_code == 200:
            (out / "model.json").write_bytes(r.content); manifest["files"].append("model.json")
        break
    for p in projects:
        r = c.get(f"/api/v1/projects/{p['id']}/archive-file")
        if r.status_code == 200:
            manifest["archive_project"] = p["name"]
            (out / "archive.zip").write_bytes(r.content); manifest["files"].append("archive.zip")
            break
        manifest["archive_status"] = r.status_code
        if r.status_code == 404:
            break  # Release ohne Archivfunktion

    import sqlite3
    db_path = os.environ["DATABASE_URL"].split("sqlite:///", 1)[1]
    from app.database import engine
    engine.dispose()
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    counts = {}
    for t in ("projects", "categories", "category_values", "generations", "testcases", "constraints"):
        try:
            counts[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        except sqlite3.Error:
            pass
    con.execute("DELETE FROM users WHERE username = 'compat-admin'")
    con.commit(); con.execute("VACUUM"); con.close()
    manifest["counts"] = counts
(out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(manifest, ensure_ascii=False))
'''


def _git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def supported_tags() -> list[str]:
    tags = []
    for t in _git("tag", "--list", "v*").split():
        try:
            ver = tuple(int(x) for x in t[1:].split("."))
        except ValueError:
            continue  # z. B. Hotfix-Tags mit Zusatz
        if ver >= FIRST_SUPPORTED:
            tags.append((ver, t))
    return [t for _, t in sorted(tags)]


def build(tag: str) -> None:
    version = tag.lstrip("v")
    out = FIXTURES / version
    with tempfile.TemporaryDirectory(prefix="great-compat-") as tmp:
        tmp = Path(tmp)
        wt = tmp / "wt"
        _git("worktree", "add", "--detach", str(wt), tag)
        try:
            inner = tmp / "inner.py"
            inner.write_text(_INNER, encoding="utf-8")
            work = tmp / "out"
            work.mkdir()
            db = tmp / "great.db"
            env = {k: val for k, val in os.environ.items() if not k.startswith("GREAT_") and k != "PYTHONPATH"}
            env.update(DATABASE_URL=f"sqlite:///{db.as_posix()}", GREAT_ALLOWED_HOSTS="testserver,localhost",
                       PYTHONIOENCODING="utf-8", JWT_SECRET_KEY="compat-fixture-" + "x" * 40,
                       JWT_REFRESH_SECRET_KEY="compat-fixture-refresh-" + "x" * 40)
            r = subprocess.run([sys.executable, str(inner), str(wt / "src"), str(work)], cwd=wt, env=env,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
            if r.returncode != 0:
                sys.exit(f"{tag}: Fehler\n{r.stderr[-3000:]}")
            if out.exists():
                shutil.rmtree(out)
            out.mkdir(parents=True)
            for f in work.iterdir():
                shutil.copy2(f, out / f.name)
            with open(db, "rb") as src, gzip.GzipFile(out / "great.db.gz", "wb", mtime=0) as dst:
                shutil.copyfileobj(src, dst)
            print(f"{tag}: {r.stdout.strip().splitlines()[-1]}")
        finally:
            _git("worktree", "remove", "--force", str(wt))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tag", nargs="?", help="Release-Tag, z. B. v2.4.1")
    parser.add_argument("--all", action="store_true", help="alle Releases ab 1.12.0")
    args = parser.parse_args()
    tags = supported_tags() if args.all else [args.tag]
    if not tags or tags == [None]:
        parser.error("Tag oder --all angeben")
    for tag in tags:
        build(tag)


if __name__ == "__main__":
    main()
