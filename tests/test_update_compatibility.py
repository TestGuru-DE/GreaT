"""Update-Kompatibilitaet: ein laufendes Startskript einer aelteren Version spielt das Update ein
und muss danach mit den neuen Dateien sauber weiterlaufen.

Hintergrund: cmd.exe liest eine Batch-Datei zeilenweise ueber die Byte-Position. Ersetzt
tools/apply_update.py die Start.bat, liest das noch laufende alte Skript an der alten Position
in der NEUEN Datei weiter. Dort muss eine Landestelle stehen, die in den neuen Ablauf springt.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
APPLY_LINE = b"python tools\\apply_update.py"
LANDING = b"goto :great_main\r\n"


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def _released_tags() -> list[str]:
    try:
        tags = _git("tag", "--list", "v*").decode().split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []
    return tags


def _old_start_bats() -> dict[str, bytes]:
    """Start.bat aller Releases, die Updates einspielen (Inhalt wie im Repository, LF)."""
    result = {}
    for tag in _released_tags():
        try:
            data = _git("show", f"{tag}:Start.bat")
        except subprocess.CalledProcessError:
            continue
        if APPLY_LINE in data:
            result[tag] = data
    return result


def _to_crlf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def _variants(old_lf: bytes, tag: str | None = None) -> list[bytes]:
    """Moegliche Fassungen einer installierten alten Start.bat.

    Git-Checkouts haben CRLF (.gitattributes). Update-Pakete vor 2.4.1 enthielten Start.bat mit LF;
    ab 2.4.1 normalisiert tools/make_release.py auf CRLF.
    """
    crlf = _to_crlf(old_lf)
    if tag is not None and _tag_key(tag) >= (2, 4, 1):
        return [crlf]
    return [old_lf.replace(b"\r\n", b"\n"), crlf]


def _tag_key(tag: str) -> tuple:
    try:
        return tuple(int(x) for x in tag.lstrip("v").split("."))
    except ValueError:
        return (0,)


def _resume_points(old_lf: bytes, tag: str | None = None) -> list[tuple[int, bytes]]:
    """(Byte-Position, alte Fassung), an der das alte Skript nach dem Update weiterliest."""
    points = []
    for variant in _variants(old_lf, tag):
        i = variant.index(APPLY_LINE)
        points.append((variant.index(b"\n", i) + 1, variant))
    return points


def _resume_offsets(old_lf: bytes, tag: str | None = None) -> set[int]:
    return {offset for offset, _ in _resume_points(old_lf, tag)}


def _new_start_bat() -> bytes:
    return _to_crlf((ROOT / "Start.bat").read_bytes())


def test_new_start_bat_has_landing_for_every_old_release():
    olds = _old_start_bats()
    if not olds:
        pytest.skip("keine Release-Tags verfuegbar (z. B. flacher Checkout)")
    new = _new_start_bat()
    for tag, old in olds.items():
        for offset, variant in _resume_points(old, tag):
            if new[:offset] == variant[:offset]:
                continue  # bis hierher byte-gleich: das alte Skript liest genau wie gewohnt weiter
            assert new[offset:offset + len(LANDING)] == LANDING, (
                f"Update von {tag}: an Byte {offset} steht keine Landestelle, sondern {new[offset:offset + 40]!r}. "
                "Start.bat vor dieser Stelle nicht aendern oder dort eine Landestelle einfuegen.")


def test_landing_area_is_skipped_on_normal_start():
    """Beim normalen Start springt das Skript vor der Landezone direkt zum Hauptteil."""
    new = _new_start_bat()
    commands = [ln.strip() for ln in new.split(b"\r\n") if ln.strip() and not ln.strip().lower().startswith(b"rem")]
    assert commands[:3] == [b"@echo off", b"setlocal", b"goto :great_main"], commands[:3]
    first_jump_end = new.index(LANDING) + len(LANDING)
    olds = _old_start_bats()
    if olds:
        assert first_jump_end <= min(min(_resume_offsets(o)) for o in olds.values()), "Kopf ragt in die Landezone"
    assert b"\r\n:great_main\r\n" in new


def test_release_package_uses_crlf_for_batch_files():
    """Das Update-Paket muss .bat-Dateien mit CRLF enthalten (wie ein Git-Checkout), sonst stimmen die
    Byte-Positionen nicht und cmd.exe findet Sprungmarken nicht zuverlaessig."""
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import make_release
    finally:
        sys.path.pop(0)
    out = make_release.normalize_for_package("Start.bat", b"@echo off\nrem x\n")
    assert out == b"@echo off\r\nrem x\r\n"
    assert make_release.normalize_for_package("Start.sh", b"#!/bin/sh\necho\n") == b"#!/bin/sh\necho\n"
    assert make_release.normalize_for_package("a.bat", b"x\r\ny\r\n") == b"x\r\ny\r\n"


def test_old_start_sh_never_reads_on_after_update():
    """Start.sh: bash hat die Update-Schleife (while true ... done) beim Start vollstaendig eingelesen und
    fuehrt nach dem Einspielen den alten Schleifenrumpf weiter aus. Die Schleife endet nur ueber 'exit',
    daher liest bash nie an der alten Byte-Position in der neuen Datei weiter."""
    checked = 0
    for tag in _released_tags():
        try:
            old = _git("show", f"{tag}:Start.sh").decode("utf-8", errors="replace")
        except subprocess.CalledProcessError:
            continue
        if "apply_update.py" not in old:
            continue
        loop = old[old.index("while true; do"):old.rindex("\ndone")]
        assert "apply_update.py" in loop, tag
        assert not re.search(r"\bbreak\b", loop), f"{tag}: Schleife kann regulaer enden"
        checked += 1
    new = (ROOT / "Start.sh").read_text(encoding="utf-8")
    loop = new[new.index("while true; do"):new.rindex("\ndone")]
    assert "apply_update.py" in loop and not re.search(r"\bbreak\b", loop), "neues Start.sh: Schleife muss so bleiben"
    if not checked:
        pytest.skip("keine Release-Tags verfuegbar")


def test_old_module_path_loads_the_same_modules():
    """Aeltere Startskripte starten 'src.app.main:app'. Das muss weiter funktionieren, ohne dass Module
    (und damit Sperr- und Abmeldelisten) doppelt entstehen."""
    code = (
        "import importlib, sys\n"
        "a = importlib.import_module('src.app.main')\n"
        "b = importlib.import_module('app.main')\n"
        "assert a is b, 'main doppelt geladen'\n"
        "import src.app.rate_limiter as r1, app.rate_limiter as r2\n"
        "assert r1 is r2, 'rate_limiter doppelt geladen'\n"
        "assert a.app is b.app\n"
        "print('OK')\n"
    )
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-1500:]
    assert "OK" in r.stdout


_FAKE_UVICORN = """import os, sys
with open(os.environ["SIM_LOG"], "a", encoding="utf-8") as fh:
    fh.write("UVICORN " + " ".join(sys.argv[1:]) + "\\n")
"""

_FAKE_NPM = "@echo off\r\nexit /b 0\r\n"

_STUB_APPLY = """import pathlib, shutil
staged = pathlib.Path('staged-Start.bat')
if staged.exists():
    shutil.move(str(staged), 'Start.bat')
    with open('sim.log', 'a') as fh:
        fh.write('APPLIED\\n')
"""


@pytest.mark.skipif(os.name != "nt", reason="cmd.exe nur unter Windows")
def _representative_tags() -> list[str]:
    """Je Gruppe alter Start.bat mit gleicher Weiterlese-Position eine Version (die neueste)."""
    by_offset: dict[tuple, str] = {}
    for tag, data in sorted(_old_start_bats().items()):
        by_offset[tuple(sorted(_resume_offsets(data, tag)))] = tag
    return sorted(by_offset.values()) or ["(keine)"]


@pytest.mark.parametrize("tag", _representative_tags())
def test_update_from_old_start_bat_really_runs_new_script(tmp_path, tag):
    """Echte Simulation mit cmd.exe: altes Start.bat laeuft, das Update ersetzt die Datei, danach muss der
    neue Startbefehl ausgefuehrt werden (statt Bruchstuecken der neuen Datei)."""
    olds = _old_start_bats()
    if tag not in olds:
        pytest.skip("keine Release-Tags verfuegbar")
    sim = tmp_path / "great"
    (sim / "tools").mkdir(parents=True)
    (sim / "frontend" / "node_modules").mkdir(parents=True)
    (sim / ".great-start").mkdir()
    (sim / "Start.bat").write_bytes(_to_crlf(olds[tag]))
    (sim / "staged-Start.bat").write_bytes(_new_start_bat())
    shutil.copy2(ROOT / "tools" / "great-env.bat", sim / "tools" / "great-env.bat")
    (sim / "tools" / "apply_update.py").write_text(_STUB_APPLY, encoding="utf-8")
    for name, target in (("requirements.txt", ".great-start/requirements.installed"),
                         ("frontend/package-lock.json", ".great-start/package-lock.installed")):
        (sim / name).write_text("{}\n", encoding="utf-8")
        (sim / target).write_text("{}\n", encoding="utf-8")
    # Eigene virtuelle Umgebung als "python" im PATH; uvicorn ist ein Ersatzmodul, das nur protokolliert
    venv = tmp_path / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True, timeout=120)
    scripts = venv / "Scripts"
    site = venv / "Lib" / "site-packages"
    (site / "uvicorn").mkdir(parents=True)
    (site / "uvicorn" / "__init__.py").write_text("", encoding="utf-8")
    (site / "uvicorn" / "__main__.py").write_text(_FAKE_UVICORN, encoding="utf-8")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "npm.cmd").write_bytes(_FAKE_NPM.encode())
    log = sim / "sim.log"
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([str(scripts), str(bin_dir), env.get("PATH", "")])
    env["SIM_LOG"] = str(log)
    env.pop("VIRTUAL_ENV", None)
    env.pop("PYTHONPATH", None)
    env.pop("GREAT_PORT", None)
    env.pop("GREAT_HOST", None)
    r = subprocess.run(["cmd.exe", "/d", "/c", str(sim / "Start.bat")], cwd=sim, env=env, capture_output=True,
                       timeout=180, stdin=subprocess.DEVNULL)
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    out = r.stdout.decode("cp850", errors="replace") + r.stderr.decode("cp850", errors="replace")
    assert "APPLIED" in text, out[-2000:]
    starts = [ln for ln in text.splitlines() if ln.startswith("UVICORN")]
    assert len(starts) == 1, f"Startbefehl {len(starts)}x ausgefuehrt\n{text}\n{out[-2000:]}"
    assert "app.main:app --app-dir src" in starts[0], starts[0]
    for marker in ("ist nicht als interner oder externer Befehl", "falsch geschrieben", "is not recognized",
                   "Syntax", "syntax"):
        assert marker not in out, f"Bruchstueck der neuen Datei ausgefuehrt: {marker}\n{out[-2000:]}"
