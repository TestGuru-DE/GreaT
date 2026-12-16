"""Abwaertskompatibilitaet mit allen unterstuetzten Releases (ab 1.12.0, erste Version mit Auto-Updater).

Fuer jedes Release liegen unter tests/fixtures/compat/<version>/ eine echte Datenbank und echte Exporte,
erzeugt mit dem Code des jeweiligen Releases (tools/make_compat_fixture.py). Geprueft wird:

1. Datenbank-Upgrade: Die aktuelle Version startet mit der alten Datenbank, ergaenzt fehlende Spalten
   und Tabellen, und alle Daten sind unveraendert lesbar (Projekte, Generierungen, Testfaelle, Abdeckung).
2. Import: Datensicherung, Modelldatei (YAML/JSON) und Projektarchiv des alten Releases lassen sich in
   die aktuelle Version einspielen.

Jede Pruefung laeuft in einem eigenen Prozess mit eigener temporaerer Datenbank, damit die gemeinsame
Test-Datenbank unberuehrt bleibt.
"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "compat"
FIRST_SUPPORTED = (1, 12, 0)


def _version_key(name: str) -> tuple:
    return tuple(int(x) for x in name.split("."))


def _fixture_versions() -> list[str]:
    if not FIXTURES.is_dir():
        return []
    return sorted((p.name for p in FIXTURES.iterdir() if (p / "manifest.json").is_file()), key=_version_key)


VERSIONS = _fixture_versions()

_CHECK = r'''
import json, os, sqlite3, sys
from pathlib import Path
mode, fixture = sys.argv[1], Path(sys.argv[2])
sys.path.insert(0, os.path.join(os.getcwd(), "src"))
from fastapi.testclient import TestClient
import app.main as m
from app.database import SessionLocal, Base, engine
from app.models.auth import User
from app.auth_utils import create_access_token

result = {}
PASSWORD = "compat-check-pass-123456"

def login(c):
    db = SessionLocal()
    user = db.query(User).filter(User.username == "compat-check").first()
    if user is None:
        user = User(username="compat-check", role="admin"); db.add(user)
    user.role = "admin"; user.is_active = True; user.default_password_active = False; user.token_version = 0
    user.set_password(PASSWORD)
    db.commit(); db.refresh(user)
    c.cookies.set("access_token", create_access_token(user.id, user.username, user.role, user.token_version))
    db.close()

def counts():
    con = sqlite3.connect(os.environ["DATABASE_URL"].split("sqlite:///", 1)[1])
    out = {}
    for t in ("projects", "categories", "category_values", "generations", "testcases", "constraints"):
        try:
            out[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        except sqlite3.Error:
            pass
    gens = [r[0] for r in con.execute("SELECT id FROM generations ORDER BY id")]
    con.close()
    return out, gens

with TestClient(m.app) as c:
    login(c)
    if mode == "upgrade":
        con = sqlite3.connect(os.environ["DATABASE_URL"].split("sqlite:///", 1)[1])
        missing = []
        for table in Base.metadata.sorted_tables:
            cols = {r[1] for r in con.execute(f"PRAGMA table_info('{table.name}')")}
            if not cols:
                missing.append(table.name)
                continue
            missing += [f"{table.name}.{col.name}" for col in table.columns if col.name not in cols]
        con.close()
        result["missing_schema"] = missing
        result["counts"], gens = counts()
        r = c.get("/api/v1/projects")
        data = r.json()
        result["projects_status"] = r.status_code
        result["projects_listed"] = len(data if isinstance(data, list) else data.get("items", []))
        bad = []
        for gid in gens:
            for path in (f"/api/v1/generations/{gid}/testcases", f"/api/v1/generations/{gid}/coverage",
                         f"/api/v1/generations/{gid}/export/csv"):
                r = c.get(path)
                if r.status_code != 200:
                    bad.append([path, r.status_code, r.text[:200]])
        projects = data if isinstance(data, list) else data.get("items", [])
        for p in projects:
            r = c.get(f"/api/v1/projects/{p['id']}/model", params={"format": "yaml"})
            if r.status_code != 200:
                bad.append([f"model {p['id']}", r.status_code, r.text[:200]])
            r = c.post(f"/api/v1/projects/{p['id']}/generate", json={"strategy": "pairwise"})
            if r.status_code >= 300:
                bad.append([f"generate {p['id']}", r.status_code, r.text[:200]])
        result["bad"] = bad
    else:
        bad = []
        before, _ = counts()
        backup = fixture / "backup.zip"
        if backup.exists():
            r = c.post("/api/backup/restore", files={"file": ("backup.zip", backup.read_bytes(), "application/zip")},
                       data={"current_password": PASSWORD})
            if r.status_code != 200:
                bad.append(["restore", r.status_code, r.text[:300]])
            login(c)  # Restore kann Nutzer ersetzen
            after, _ = counts()
            # Wiederherstellen ergaenzt den Bestand (gleichnamige Projekte erhalten einen Zusatz)
            result["restored"] = {k: after.get(k, 0) - before.get(k, 0) for k in after}
        for name, ctype in (("model.yaml", "text/yaml"), ("model.json", "application/json")):
            f = fixture / name
            if f.exists():
                r = c.post("/api/v1/projects/import-model", params={"content_type": ctype}, content=f.read_bytes(),
                           headers={"Content-Type": ctype})
                if r.status_code >= 300:
                    bad.append([name, r.status_code, r.text[:300]])
        f = fixture / "archive.zip"
        if f.exists():
            r = c.post("/api/v1/projects/import-archive", files={"file": ("archive.zip", f.read_bytes(), "application/zip")})
            if r.status_code >= 300:
                bad.append(["archive", r.status_code, r.text[:300]])
        result["bad"] = bad
print("RESULT " + json.dumps(result, ensure_ascii=False))
'''

_cache: dict[tuple[str, str], dict] = {}


def _run(mode: str, version: str, tmp_root: Path) -> dict:
    key = (mode, version)
    if key in _cache:
        return _cache[key]
    fixture = FIXTURES / version
    work = tmp_root / f"{mode}-{version}"
    work.mkdir(parents=True, exist_ok=True)
    db = work / "great.db"
    if mode == "upgrade":
        with gzip.open(fixture / "great.db.gz", "rb") as src, open(db, "wb") as dst:
            shutil.copyfileobj(src, dst)
    script = work / "check.py"
    script.write_text(_CHECK, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GREAT_") and k != "PYTHONPATH"}
    env.update(DATABASE_URL=f"sqlite:///{db.as_posix()}", GREAT_ALLOWED_HOSTS="testserver",
               PYTHONIOENCODING="utf-8", JWT_SECRET_KEY="compat-check-" + "x" * 40,
               JWT_REFRESH_SECRET_KEY="compat-check-refresh-" + "x" * 40,
               GREAT_DATA_DIR=str(work / "data"))
    r = subprocess.run([sys.executable, str(script), mode, str(fixture)], cwd=ROOT, env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=600)
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("RESULT ")]
    assert r.returncode == 0 and lines, f"{mode} {version}: Prozess fehlgeschlagen\n{r.stderr[-3000:]}"
    _cache[key] = json.loads(lines[-1][len("RESULT "):])
    return _cache[key]


@pytest.fixture(scope="module")
def tmp_root(tmp_path_factory):
    return tmp_path_factory.mktemp("compat")


def test_fixtures_cover_every_supported_release():
    """Zu jedem Release ab 1.12.0 (Git-Tags) gibt es Kompatibilitaets-Fixtures."""
    try:
        tags = subprocess.run(["git", "tag", "--list", "v*"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("git nicht verfuegbar")
    expected = set()
    for t in tags:
        try:
            ver = tuple(int(x) for x in t[1:].split("."))
        except ValueError:
            continue
        if ver >= FIRST_SUPPORTED:
            expected.add(t[1:])
    if not expected:
        pytest.skip("keine Release-Tags verfuegbar (z. B. flacher Checkout)")
    missing = sorted(expected - set(VERSIONS), key=_version_key)
    assert not missing, f"Fixtures fehlen fuer: {missing} -> python tools/make_compat_fixture.py v<version>"


def test_current_version_has_fixture_after_release():
    """Hinweis fuer die Release-Checkliste: die aktuelle Version ist (spaetestens nach dem Release) abgedeckt."""
    sys.path.insert(0, str(ROOT / "src"))
    from app.version import __version__ as current  # noqa: E402
    assert VERSIONS, "keine Kompatibilitaets-Fixtures vorhanden"
    assert _version_key(VERSIONS[-1]) <= _version_key(current)


@pytest.mark.parametrize("version", VERSIONS)
def test_database_upgrade_from_release(version, tmp_root):
    manifest = json.loads((FIXTURES / version / "manifest.json").read_text(encoding="utf-8"))
    res = _run("upgrade", version, tmp_root)
    assert res["missing_schema"] == [], f"{version}: nach dem Start fehlen {res['missing_schema']}"
    for table, n in manifest["counts"].items():
        assert res["counts"].get(table) == n, f"{version}: {table} {res['counts'].get(table)} statt {n}"
    assert res["projects_status"] == 200
    assert res["projects_listed"] == manifest["projects"]
    assert res["bad"] == [], f"{version}: {res['bad']}"


@pytest.mark.parametrize("version", VERSIONS)
def test_import_exports_from_release(version, tmp_root):
    manifest = json.loads((FIXTURES / version / "manifest.json").read_text(encoding="utf-8"))
    assert "backup.zip" in manifest["files"] and "model.yaml" in manifest["files"], manifest["files"]
    res = _run("import", version, tmp_root)
    assert res["bad"] == [], f"{version}: {res['bad']}"
    for table in ("projects", "categories", "generations", "testcases", "constraints"):
        if table in manifest["counts"]:
            assert res["restored"].get(table) == manifest["counts"][table], (
                f"{version}: {table} wiederhergestellt {res['restored'].get(table)} statt {manifest['counts'][table]}")
