"""Updater: Versionen, Release-Auswahl, Signatur, Bereitlegen, Einspielen (Nutzerdaten bleiben erhalten), API."""
import base64
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.database import SessionLocal
from app.updater import core

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import apply_update  # noqa: E402
import make_release  # noqa: E402


# ---------------------------------------------------------------------------
# Hilfen
# ---------------------------------------------------------------------------

@pytest.fixture
def keypair():
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return private, public


def _release(tag, prerelease=False, draft=False, signed=True):
    version = tag.lstrip("v")
    assets = [{"name": f"great-{version}.zip", "browser_download_url": f"https://x/{version}.zip"},
              {"name": f"great-{version}.zip.sig", "browser_download_url": f"https://x/{version}.zip.sig"}]
    return {"tag_name": tag, "name": f"G.R.E.A.T. {tag}", "body": "Neu: alles", "draft": draft,
            "prerelease": prerelease, "published_at": "2026-12-01T10:00:00Z", "html_url": "https://x",
            "assets": assets if signed else []}


def _package(version, extra=None):
    files = {"src/app/version.py": f'__version__ = "{version}"\n'.encode(), "README.md": b"neu\n",
             "src/app/neu.py": b"x = 1\n"}
    files.update(extra or {})
    return make_release.build_package(version, files)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


# ---------------------------------------------------------------------------
# Versionen und Release-Auswahl
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("a, b, newer", [
    ("1.12.0", "1.11.2", True), ("1.11.2", "1.11.2", False), ("1.11.10", "1.11.9", True),
    ("1.12.0-rc1", "1.11.2", True), ("1.12.0", "1.12.0-rc1", True), ("1.12.0-rc1", "1.12.0", False),
    ("quatsch", "1.0.0", False),
])
def test_is_newer(a, b, newer):
    assert core.is_newer(a, b) is newer


def test_latest_release_ignores_drafts_and_prereleases():
    releases = [_release("v1.13.0", draft=True), _release("v1.12.0-rc1", prerelease=True), _release("v1.11.9")]
    assert core.latest_release(False, releases).version == "1.11.9"
    assert core.latest_release(True, releases).version == "1.12.0-rc1"


def test_release_without_signed_package_is_not_installable():
    info = core.latest_release(False, [_release("v1.12.0", signed=False)])
    assert info.as_dict()["installable"] is False
    assert info.installable_reason == "no_signed_package"


def test_check_for_update_stores_status(db):
    core.save_settings(db, "check", True, False)
    status = core.check_for_update(db, releases=[_release("v99.0.0")])
    assert status["update_available"] is True
    assert status["latest"]["version"] == "99.0.0"
    assert core.check_for_update(db, releases=[_release("v0.1.0")])["update_available"] is False


def test_settings_validation(db):
    with pytest.raises(ValueError):
        core.save_settings(db, "immer", True, False)
    assert core.save_settings(db, "off", False, True) == {"mode": "off", "check_on_start": False,
                                                           "allow_prerelease": True}


# ---------------------------------------------------------------------------
# Signatur und Entpacken
# ---------------------------------------------------------------------------

def test_signature_valid_and_tampered(keypair):
    private, public = keypair
    package = _package("2.0.0")
    signature = base64.b64encode(private.sign(package)).decode()
    assert core.verify_signature(package, signature, public) is True
    assert core.verify_signature(package + b"x", signature, public) is False
    other = Ed25519PrivateKey.generate().public_key().public_bytes(serialization.Encoding.Raw,
                                                                    serialization.PublicFormat.Raw)
    assert core.verify_signature(package, signature, other) is False


def test_make_release_sign_matches_verify(tmp_path, keypair):
    private, public = keypair
    key = tmp_path / "key.pem"
    key.write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
    package = _package("2.0.0")
    assert core.verify_signature(package, make_release.sign(package, key), public)


def test_extract_package_ok(tmp_path):
    names = core.extract_package(_package("2.0.0"), tmp_path / "s", "2.0.0")
    assert "RELEASE_MANIFEST.txt" in names
    assert (tmp_path / "s" / "src" / "app" / "neu.py").read_text() == "x = 1\n"


def _raw_zip(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


@pytest.mark.parametrize("bad", [
    {"../boese.py": b"x"},
    {"great.db": b"x"},
    {"jwt_secrets.json": b"{}"},
    {"great_secret.key": b"x"},
])
def test_extract_rejects_dangerous_paths(tmp_path, bad):
    files = {"src/app/version.py": b'__version__ = "2.0.0"\n', **bad}
    files["RELEASE_MANIFEST.txt"] = ("\n".join(sorted(set(files) | {"RELEASE_MANIFEST.txt"})) + "\n").encode()
    with pytest.raises(ValueError):
        core.extract_package(_raw_zip(files), tmp_path / "s", "2.0.0")


def test_extract_rejects_wrong_version_and_manifest_mismatch(tmp_path):
    with pytest.raises(ValueError):
        core.extract_package(_package("2.0.0"), tmp_path / "s", "3.0.0")
    files = {"src/app/version.py": b'__version__ = "2.0.0"\n', "RELEASE_MANIFEST.txt": b"src/app/version.py\n",
             "heimlich.py": b"x"}
    with pytest.raises(ValueError):
        core.extract_package(_raw_zip(files), tmp_path / "s", "2.0.0")


# ---------------------------------------------------------------------------
# Bereitlegen
# ---------------------------------------------------------------------------

@pytest.fixture
def sandbox(tmp_path, monkeypatch, keypair):
    """Updater mit eigenem Installationsordner, Schluessel und Download-Attrappe."""
    private, public = keypair
    monkeypatch.setattr(core, "UPDATES_DIR", tmp_path / "updates")
    monkeypatch.setattr(core, "BACKUPS_DIR", tmp_path / "backups")
    monkeypatch.setattr(core, "install_kind", lambda root=None: "package")
    monkeypatch.setattr(core, "public_key_bytes", lambda: public)
    package = _package("99.0.0")
    blobs = {"https://x/99.0.0.zip": package,
             "https://x/99.0.0.zip.sig": base64.b64encode(private.sign(package))}
    return tmp_path, blobs


def test_prepare_update_with_backup(db, sandbox):
    tmp, blobs = sandbox
    core.save_settings(db, "check", True, False)
    status = core.prepare_update(db, backup=True, releases=[_release("v99.0.0")], downloader=blobs.__getitem__)
    pending = json.loads((tmp / "updates" / "pending.json").read_text(encoding="utf-8"))
    assert pending["version"] == "99.0.0" and status["pending_version"] == "99.0.0"
    assert (Path(pending["staging_dir"]) / "src" / "app" / "neu.py").exists()
    assert any(name.endswith(".zip") for name in pending["backup"]["files"])
    assert (tmp / "backups" / pending["backup"]["files"][0]).exists()
    # Kopie der Test-Datenbank (ueber die Verbindung der App, nie die reale great.db)
    db_copies = [name for name in pending["backup"]["files"] if name.endswith(".db")]
    assert db_copies and (tmp / "backups" / db_copies[0]).stat().st_size > 0


def test_prepare_update_without_backup(db, sandbox):
    tmp, blobs = sandbox
    core.prepare_update(db, backup=False, releases=[_release("v99.0.0")], downloader=blobs.__getitem__)
    assert json.loads((tmp / "updates" / "pending.json").read_text(encoding="utf-8"))["backup"] is None
    assert not (tmp / "backups").exists()


def test_prepare_update_rejects_bad_signature(db, sandbox):
    tmp, blobs = sandbox
    blobs["https://x/99.0.0.zip.sig"] = base64.b64encode(b"0" * 64)
    with pytest.raises(core.UpdateError) as err:
        core.prepare_update(db, backup=True, releases=[_release("v99.0.0")], downloader=blobs.__getitem__)
    assert err.value.args[0] == "bad_signature"
    assert not (tmp / "updates" / "pending.json").exists()
    assert not (tmp / "backups").exists()  # keine Sicherung fuer ein abgelehntes Paket


def test_prepare_update_not_for_git_clone(db, sandbox, monkeypatch):
    monkeypatch.setattr(core, "install_kind", lambda root=None: "git")
    with pytest.raises(core.UpdateError) as err:
        core.prepare_update(db, backup=True, releases=[_release("v99.0.0")])
    assert err.value.args[0] == "install_kind_git"


def test_install_kind_detects_git(tmp_path):
    assert core.install_kind(tmp_path) == "package"
    (tmp_path / ".git").mkdir()
    assert core.install_kind(tmp_path) == "git"


# ---------------------------------------------------------------------------
# Einspielen (tools/apply_update.py)
# ---------------------------------------------------------------------------

def _install(root: Path, version: str, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    (root / "src/app").mkdir(parents=True, exist_ok=True)
    (root / "src/app/version.py").write_text(f'__version__ = "{version}"\n', encoding="utf-8")
    manifest = sorted(set(files) | {"src/app/version.py", "RELEASE_MANIFEST.txt"})
    (root / "RELEASE_MANIFEST.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")


def _stage(root: Path, version: str, package: bytes) -> None:
    staging = root / "updates" / "staging" / version
    core.extract_package(package, staging, version)
    (root / "updates" / "pending.json").write_text(json.dumps({
        "version": version, "staging_dir": str(staging), "previous_version": "1.0.0"}), encoding="utf-8")


@pytest.fixture
def installation(tmp_path):
    root = tmp_path / "great"
    _install(root, "1.0.0", {"README.md": "alt\n", "src/app/alt_entfernt.py": "alt\n", "src/app/main.py": "alt\n"})
    # Nutzerdaten
    (root / "great.db").write_bytes(b"DATEN")
    (root / "jwt_secrets.json").write_text('{"k": 1}')
    (root / ".env").write_text("GREAT_PORT=9000\n")
    (root / "backups").mkdir()
    (root / "backups" / "alt.zip").write_bytes(b"SICHERUNG")
    return root


def test_apply_installs_and_keeps_user_data(installation):
    _stage(installation, "2.0.0", _package("2.0.0", {"src/app/main.py": b"neu\n"}))
    assert apply_update.apply(installation) == 0
    assert (installation / "src/app/version.py").read_text() == '__version__ = "2.0.0"\n'
    assert (installation / "src/app/main.py").read_text() == "neu\n"
    assert (installation / "src/app/neu.py").exists()
    assert not (installation / "src/app/alt_entfernt.py").exists()  # gehoerte zur alten Version
    assert (installation / "great.db").read_bytes() == b"DATEN"
    assert (installation / "jwt_secrets.json").read_text() == '{"k": 1}'
    assert (installation / ".env").read_text() == "GREAT_PORT=9000\n"
    assert (installation / "backups" / "alt.zip").read_bytes() == b"SICHERUNG"
    previous = installation / "updates" / "previous" / "1.0.0"
    assert (previous / "src/app/main.py").read_text() == "alt\n"
    assert not (previous / "great.db").exists()
    result = json.loads((installation / "updates" / "last-update.json").read_text(encoding="utf-8"))
    assert result["ok"] is True and not (installation / "updates" / "pending.json").exists()


def test_apply_without_pending_does_nothing(installation):
    assert apply_update.apply(installation) == 0
    assert (installation / "src/app/version.py").read_text() == '__version__ = "1.0.0"\n'


def test_apply_rolls_back_on_error(installation, monkeypatch):
    _stage(installation, "2.0.0", _package("2.0.0", {"src/app/main.py": b"neu\n"}))
    original_copy = apply_update.shutil.copy2
    calls = {"n": 0}

    def failing_copy(src, dst, *a, **kw):
        if "staging" in str(src):
            calls["n"] += 1
            if calls["n"] == 3:
                raise OSError("Datentraeger voll")
        return original_copy(src, dst, *a, **kw)

    monkeypatch.setattr(apply_update.shutil, "copy2", failing_copy)
    assert apply_update.apply(installation) == 1
    assert (installation / "src/app/version.py").read_text() == '__version__ = "1.0.0"\n'
    assert (installation / "src/app/main.py").read_text() == "alt\n"
    assert not (installation / "src/app/neu.py").exists()
    assert (installation / "great.db").read_bytes() == b"DATEN"
    result = json.loads((installation / "updates" / "last-update.json").read_text(encoding="utf-8"))
    assert result["ok"] is False


def test_apply_refuses_git_clone(installation):
    _stage(installation, "2.0.0", _package("2.0.0"))
    (installation / ".git").mkdir()
    assert apply_update.apply(installation) == 0
    assert (installation / "src/app/version.py").read_text() == '__version__ = "1.0.0"\n'


@pytest.mark.parametrize("path, protected", [
    ("great.db", True), ("data/other.db-wal", True), ("jwt_secrets.json", True), ("great_secret.key", True),
    (".env", True),
    (".env.example", False), ("backups/x.zip", True), ("updates/pending.json", True),
    ("frontend/node_modules/x/y.js", True), ("src/app/main.py", False), ("README.md", False),
])
def test_protected_paths(path, protected):
    assert apply_update.is_protected(path) is protected


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def test_api_admin_only(auth_client, admin_client):
    assert auth_client.get("/api/updates").status_code == 403
    overview = admin_client.get("/api/updates").json()
    assert overview["current_version"] and overview["install_kind"] in ("git", "package", "frozen")


def test_api_settings_roundtrip(admin_client):
    resp = admin_client.put("/api/updates/settings", json={"mode": "auto", "check_on_start": True,
                                                           "allow_prerelease": True})
    assert resp.status_code == 200
    assert resp.json()["settings"] == {"mode": "auto", "check_on_start": True, "allow_prerelease": True}
    bad = admin_client.put("/api/updates/settings", json={"mode": "sofort"})
    assert bad.status_code == 422 and bad.json()["detail"]["code"] == "invalid_update_mode"


def test_api_prepare_in_git_clone_rejected(admin_client):
    # Das Test-Repository ist ein Git-Klon: Installation ist dort nicht vorgesehen
    resp = admin_client.post("/api/updates/prepare", json={"backup": True})
    assert resp.status_code == 409
    assert resp.json()["detail"]["code"] == "update_install_kind_git"


def test_api_restart_needs_start_script(admin_client, monkeypatch):
    monkeypatch.delenv("GREAT_RESTART_SUPPORTED", raising=False)
    resp = admin_client.post("/api/updates/restart")
    assert resp.status_code == 409 and resp.json()["detail"]["code"] == "restart_not_supported"


def test_api_tokens_blocked(client, admin_client):
    from app.api_token_service import create_api_token
    from app.models.auth import User
    session = SessionLocal()
    try:
        admin = session.query(User).filter(User.username == "testadmin").one()
        raw, _ = create_api_token(session, admin, "upd", ["projects:read", "projects:write"])
    finally:
        session.close()
    assert client.get("/api/updates", headers={"Authorization": f"Bearer {raw}"}).status_code == 403
