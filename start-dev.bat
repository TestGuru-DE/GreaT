@echo off
setlocal

rem G.R.E.A.T. Entwicklungsmodus: Backend mit Hot-Reload und Vite-Dev-Server (Port 5173).
rem Port und Host wie bei Start.bat: Umgebungsvariable, sonst .env, sonst 8000 / 127.0.0.1.

cd /d "%~dp0"
call tools\great-env.bat

rem Vorhandene virtuelle Umgebung .venv verwenden (sonst das Python aus dem PATH)
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"

echo ================================================
echo  G.R.E.A.T. - Entwicklungsmodus
echo ================================================
echo  Backend:  http://localhost:%GREAT_PORT%
echo  Frontend: http://localhost:5173 (Vite Hot-Reload)
echo.
echo  Dieses Fenster = Backend  (Strg+C zum Stoppen)
echo  Ein zweites Fenster startet fuer den Vite-Server
echo  -^> Bitte beide Fenster schliessen zum Beenden!
echo ================================================
echo.

rem Voraussetzungen (Pakete installiert Start.bat bzw. die Anleitung INSTALLATION.md)
python --version >nul 2>&1
if errorlevel 1 goto :no_python
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 goto :old_python
call npm.cmd --version >nul 2>&1
if errorlevel 1 goto :no_node
if not exist "frontend\node_modules" (
  echo Frontend-Pakete fehlen, installiere sie (npm ci^)...
  pushd frontend
  call npm.cmd ci --no-audit --no-fund
  if errorlevel 1 (
    popd
    goto :npm_failed
  )
  popd
)

echo [1/3] Baue Frontend fuer Port %GREAT_PORT%...
pushd frontend
call npm.cmd run build
if errorlevel 1 (
  popd
  goto :build_failed
)
popd

echo [2/3] Starte Vite Dev-Server in separatem Fenster...
start "GREAT Frontend Dev (Port 5173) - Fenster schliessen zum Stoppen" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 2 /nobreak >nul

echo [3/3] Starte FastAPI Backend (dieses Fenster)...
echo.
set PYTHONPATH=src
python -m uvicorn app.main:app --app-dir src --host %GREAT_HOST% --port %GREAT_PORT% --reload
goto :eof

:no_python
echo FEHLER: Python wurde nicht gefunden. Python 3.11 oder neuer installieren (siehe INSTALLATION.md).
pause
exit /b 1

:old_python
echo FEHLER: Python 3.11 oder neuer erforderlich.
python --version
pause
exit /b 1

:no_node
echo FEHLER: Node.js / npm wurde nicht gefunden. Node.js 22.12 oder neuer (LTS) installieren.
pause
exit /b 1

:npm_failed
echo FEHLER: Installation der Frontend-Pakete fehlgeschlagen. Bitte die Meldung oben pruefen.
pause
exit /b 1

:build_failed
echo FEHLER: Frontend-Build fehlgeschlagen. Bitte die Meldung oben pruefen.
pause
exit /b 1
