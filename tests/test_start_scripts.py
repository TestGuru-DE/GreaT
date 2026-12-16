"""Startskripte: Port und Host aus .env, einheitliche Voraussetzungen.

Start.bat, start-dev.bat und Start.sh lesen GREAT_PORT und GREAT_HOST ueber gemeinsame
Hilfsskripte (tools/great-env.bat bzw. tools/great-env.sh) aus der .env im Projektordner.
Vorrang: gesetzte Umgebungsvariable > .env > Standard (8000 / 127.0.0.1).
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ENV_BAT = REPO / "tools" / "great-env.bat"
ENV_SH = REPO / "tools" / "great-env.sh"

CASES = [
    # (Inhalt der .env oder None, Umgebung, erwarteter Port, erwarteter Host)
    (None, {}, "8000", "127.0.0.1"),
    ("GREAT_PORT=9000\nGREAT_HOST=0.0.0.0\n", {}, "9000", "0.0.0.0"),
    ("# GREAT_PORT=1111\nLOG_LEVEL=INFO\nGREAT_PORT=9001\n", {}, "9001", "127.0.0.1"),
    ('GREAT_PORT="9002"\n', {}, "9002", "127.0.0.1"),
    ("GREAT_PORT=9000\nGREAT_HOST=0.0.0.0\n", {"GREAT_PORT": "7000", "GREAT_HOST": "::1"}, "7000", "::1"),
]


def _clean_env(extra: dict) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("GREAT_PORT", "GREAT_HOST")}
    env.update(extra)
    return env


def _write_env(tmp_path: Path, content, crlf: bool) -> None:
    if content is not None:
        data = content.replace("\n", "\r\n") if crlf else content
        (tmp_path / ".env").write_bytes(data.encode("utf-8"))


@pytest.mark.skipif(sys.platform != "win32", reason="Batch-Skript nur unter Windows ausfuehrbar")
@pytest.mark.parametrize("content,extra,port,host", CASES)
def test_great_env_bat(tmp_path, content, extra, port, host):
    _write_env(tmp_path, content, crlf=True)
    probe = tmp_path / "probe.bat"
    probe.write_text(f'@echo off\r\ncall "{ENV_BAT}"\r\necho PORT=[%GREAT_PORT%] HOST=[%GREAT_HOST%]\r\n',
                     encoding="utf-8")
    out = subprocess.run(
        ["cmd", "/c", str(probe)],
        cwd=tmp_path, env=_clean_env(extra), capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    assert f"PORT=[{port}] HOST=[{host}]" in out.stdout


def _bash():
    candidates = [shutil.which("bash")] if sys.platform != "win32" else [
        r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files (x86)\Git\bin\bash.exe"]
    return next((c for c in candidates if c and Path(c).exists()), None)


@pytest.mark.skipif(_bash() is None, reason="bash nicht vorhanden")
@pytest.mark.parametrize("content,extra,port,host", CASES)
def test_great_env_sh(tmp_path, content, extra, port, host):
    # .env aus Windows-Editoren kann CRLF enthalten
    _write_env(tmp_path, content, crlf=True)
    script = ENV_SH.as_posix()
    out = subprocess.run(
        [_bash(), "-c", f'set -e; . "{script}"; echo "PORT=[$GREAT_PORT] HOST=[$GREAT_HOST]"'],
        cwd=tmp_path, env=_clean_env(extra), capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    assert f"PORT=[{port}] HOST=[{host}]" in out.stdout


def _read(name: str) -> str:
    return (REPO / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["Start.bat", "start-dev.bat"])
def test_batch_scripts_use_shared_env_reader_after_cd(name):
    text = _read(name)
    cd = text.index('cd /d "%~dp0"')
    call = text.index(r"call tools\great-env.bat")
    assert cd < call, ".env muss im Projektordner gelesen werden (erst cd, dann .env)"
    assert "findstr" not in text, "eigene .env-Auswertung im Skript statt gemeinsamem Hilfsskript"
    assert "set GREAT_PORT=8000" not in text


def test_start_sh_uses_shared_env_reader():
    text = _read("Start.sh")
    assert ". tools/great-env.sh" in text
    assert "grep -E '^GREAT_HOST=' .env" not in text


@pytest.mark.parametrize("name", ["Start.bat", "start-dev.bat", "Start.sh", "build-exe.bat"])
def test_scripts_require_python_311(name):
    text = _read(name)
    assert "3.10" not in text, f"{name} nennt noch Python 3.10"
    assert "3.11" in text


def test_start_dev_has_no_fixed_port_and_checks_dependencies():
    text = _read("start-dev.bat")
    assert "Port 8000" not in text
    assert "python --version" in text
    assert "node_modules" in text


def test_start_bat_uses_existing_venv():
    text = _read("Start.bat")
    assert r".venv\Scripts\activate.bat" in text


def test_banner_shows_port_after_env_was_read():
    text = _read("Start.bat")
    assert text.index(r"call tools\great-env.bat") < text.index("http://localhost:%GREAT_PORT%")
    assert re.search(r"uvicorn .*--port %GREAT_PORT%", text)


# --- Reihenfolge Paketinstallation, Build und Backend-Start ---
# Start.bat ruft npm.cmd direkt auf (PowerShell blockiert npm.ps1); beide Schreibweisen gelten.
_BUILD = re.compile(r"\bnpm(?:\.cmd)? run build\b")


def _build_pos(content: str) -> int:
    match = _BUILD.search(content)
    return match.start() if match else -1


def test_start_bat_builds_frontend_for_port_8000():
    # REQ-4015
    content = (REPO / 'Start.bat').read_text(encoding='utf-8')
    build_pos = _build_pos(content)
    uvicorn_pos = content.find('python -m uvicorn')
    assert build_pos != -1, 'Start.bat must build the frontend for the 8000-start path'
    assert uvicorn_pos != -1, 'Start.bat must still start uvicorn'
    assert build_pos < uvicorn_pos, 'Frontend build must happen before backend start so port 8000 shows the updated UI'


def test_start_bat_installs_frontend_packages_before_build():
    # Frischer Klon: ohne npm ci fehlt tsc und der Build bricht ab
    content = (REPO / 'Start.bat').read_text(encoding='utf-8')
    install_pos = content.find('npm.cmd ci')
    assert install_pos != -1, 'Start.bat must install frontend packages'
    assert install_pos < _build_pos(content), 'Packages must be installed before the build'


def test_start_dev_bat_builds_frontend_before_backend_start():
    # REQ-1202
    content = (REPO / 'start-dev.bat').read_text(encoding='utf-8')
    build_pos = _build_pos(content)
    uvicorn_pos = content.find('python -m uvicorn')
    assert build_pos != -1, 'start-dev.bat must build frontend so port 8000 and 5173 share the same UI baseline'
    assert uvicorn_pos != -1, 'start-dev.bat must still start uvicorn'
    assert build_pos < uvicorn_pos, 'Frontend build must happen before backend start in start-dev workflow'
