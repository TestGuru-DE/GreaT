"""Einspielen eines Updates: Angaben aus pending.json werden geprueft (feste Pfade, gueltige Versionen,
kein Downgrade); nichts ausserhalb von updates/ wird geloescht oder als Quelle verwendet."""
import json

import pytest

from test_updater import _install, _package, _stage, apply_update  # noqa: F401  (Hilfen und Fixture)
from test_updater import installation  # noqa: F401


def _pending(root, **changes):
    path = root / "updates" / "pending.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(changes)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_previous_version_with_path_parts_does_not_delete_outside(installation):
    victim = installation / "wichtig"
    victim.mkdir()
    (victim / "daten.txt").write_text("bleibt")
    _stage(installation, "2.0.0", _package("2.0.0"))
    _pending(installation, previous_version="../../wichtig")
    apply_update.apply(installation)
    assert (victim / "daten.txt").read_text() == "bleibt"


def test_foreign_staging_dir_is_rejected(installation, tmp_path):
    foreign = tmp_path / "fremd"
    _stage(installation, "2.0.0", _package("2.0.0", {"src/app/main.py": b"neu\n"}))
    staged = installation / "updates" / "staging" / "2.0.0"
    staged.rename(foreign)
    _pending(installation, staging_dir=str(foreign))
    assert apply_update.apply(installation) == 1
    assert (installation / "src/app/main.py").read_text() == "alt\n"
    assert not (installation / "updates" / "pending.json").exists()


@pytest.mark.parametrize("version", ["../2.0.0", "2.0.0/../../x", "", "abc"])
def test_invalid_version_is_rejected(installation, version):
    _stage(installation, "2.0.0", _package("2.0.0", {"src/app/main.py": b"neu\n"}))
    _pending(installation, version=version)
    assert apply_update.apply(installation) == 1
    assert (installation / "src/app/main.py").read_text() == "alt\n"


def test_downgrade_is_rejected(installation):
    _install(installation, "3.0.0", {"README.md": "alt\n", "src/app/main.py": "alt\n"})
    _stage(installation, "2.0.0", _package("2.0.0", {"src/app/main.py": b"neu\n"}))
    assert apply_update.apply(installation) == 1
    assert (installation / "src/app/main.py").read_text() == "alt\n"


def test_backup_folder_uses_installed_version(installation):
    _stage(installation, "2.0.0", _package("2.0.0", {"src/app/main.py": b"neu\n"}))
    _pending(installation, previous_version="9.9.9")
    assert apply_update.apply(installation) == 0
    assert (installation / "updates" / "previous" / "1.0.0" / "src/app/main.py").read_text() == "alt\n"
