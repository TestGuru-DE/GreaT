@echo off
setlocal
rem Direkt zum Hauptteil. Der folgende Block wird nie normal ausgefuehrt: Er faengt Startskripte
rem aelterer Versionen auf, die waehrend eines Updates an fester Byte-Position weiterlesen
rem (siehe tests\test_update_compatibility.py). Bitte diesen Kopf nicht veraendern.
goto :great_main
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ----------------------------------------------------
goto :great_main
rem ------------------
goto :great_main
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem ------------------------------------------------------------------------------------
rem 
goto :great_main
rem ----------------------
goto :great_main

:great_main

rem G.R.E.A.T. Startskript fuer Windows
rem Installiert fehlende oder geaenderte Abhaengigkeiten automatisch:
rem   - Python-Pakete, wenn sich requirements.txt seit der letzten Installation geaendert hat
rem   - Frontend-Pakete, wenn frontend\node_modules fehlt oder package-lock.json geaendert wurde
rem Merker der letzten erfolgreichen Installation liegen in .great-start\ (nicht versioniert).

cd /d "%~dp0"
if not exist ".great-start" mkdir ".great-start"

rem Port und Netzwerk: Umgebungsvariable, sonst Zeile in .env, sonst Standard
rem (Port 8000, nur dieser Rechner). Fuer Zugriff aus dem Netz GREAT_HOST=0.0.0.0 setzen,
rem siehe docs\BETRIEB.md.
call tools\great-env.bat

rem Vorhandene virtuelle Umgebung .venv verwenden (sonst das Python aus dem PATH)
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"

echo ================================================
echo  G.R.E.A.T. - TestcaseDesigner
echo ================================================
echo  Server laeuft auf Port %GREAT_PORT%
echo  URL:      http://localhost:%GREAT_PORT%
echo  API-Docs: http://localhost:%GREAT_PORT%/docs
echo.
echo  Strg+C zum Beenden des Servers
echo ================================================
echo.

rem ---------------------------------------------------------------
rem [1/4] Python pruefen
rem ---------------------------------------------------------------
echo [1/4] Pruefe Python...
python --version >nul 2>&1
if errorlevel 1 goto :no_python
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 goto :old_python

rem Updater: Neustart ueber "Jetzt neu starten" (Exit-Code 75) wird hier unterstuetzt
set GREAT_RESTART_SUPPORTED=1

:start_cycle
rem ---------------------------------------------------------------
rem Bereitgelegtes Update einspielen (Nutzerdaten bleiben unberuehrt)
rem ---------------------------------------------------------------
python tools\apply_update.py

rem ---------------------------------------------------------------
rem [2/4] Python-Pakete (nur wenn requirements.txt geaendert)
rem ---------------------------------------------------------------
fc /b "requirements.txt" ".great-start\requirements.installed" >nul 2>&1
if not errorlevel 1 (
  echo [2/4] Python-Pakete sind aktuell.
  goto :frontend_deps
)
echo [2/4] Installiere Python-Pakete aus requirements.txt...
python -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :pip_failed
copy /y "requirements.txt" ".great-start\requirements.installed" >nul

:frontend_deps
rem ---------------------------------------------------------------
rem [3/4] Frontend-Pakete (nur wenn fehlend oder package-lock.json geaendert)
rem ---------------------------------------------------------------
call npm.cmd --version >nul 2>&1
if errorlevel 1 goto :no_node
pushd frontend
if errorlevel 1 goto :no_frontend_dir
if not exist "node_modules" goto :npm_install
fc /b "package-lock.json" "..\.great-start\package-lock.installed" >nul 2>&1
if errorlevel 1 goto :npm_install
echo [3/4] Frontend-Pakete sind aktuell.
goto :build

:npm_install
echo [3/4] Installiere Frontend-Pakete (npm ci), das dauert beim ersten Mal etwas...
call npm.cmd ci --no-audit --no-fund
if errorlevel 1 goto :npm_failed
copy /y "package-lock.json" "..\.great-start\package-lock.installed" >nul

:build
rem ---------------------------------------------------------------
rem [4/4] Frontend bauen und Backend starten
rem ---------------------------------------------------------------
echo [4/4] Baue Frontend fuer Port %GREAT_PORT%...
call npm.cmd run build
if errorlevel 1 goto :build_failed
popd

echo.
echo Starte FastAPI Backend...
set PYTHONPATH=src
python -m uvicorn app.main:app --app-dir src --host %GREAT_HOST% --port %GREAT_PORT%
rem Exit-Code 75: Neustart fuer ein Update angefordert
if errorlevel 75 if not errorlevel 76 (
  echo.
  echo Neustart fuer das Update...
  goto :start_cycle
)
goto :eof

rem ---------------------------------------------------------------
rem Fehlerbehandlung
rem ---------------------------------------------------------------
:no_python
echo.
echo FEHLER: Python wurde nicht gefunden.
echo        Python 3.11 oder neuer installieren: https://www.python.org/downloads/
echo        Bei der Installation "Add python.exe to PATH" anhaken, dann Start.bat neu starten.
pause
exit /b 1

:old_python
echo.
echo FEHLER: Python 3.11 oder neuer erforderlich.
python --version
pause
exit /b 1

:pip_failed
echo.
echo FEHLER: Installation der Python-Pakete fehlgeschlagen. Bitte die Meldung oben pruefen.
pause
exit /b 1

:no_node
echo.
echo FEHLER: Node.js / npm wurde nicht gefunden.
echo        Node.js 22.12 oder neuer (LTS) installieren: https://nodejs.org/ und Start.bat neu starten.
pause
exit /b 1

:no_frontend_dir
echo.
echo FEHLER: Verzeichnis "frontend" nicht gefunden.
pause
exit /b 1

:npm_failed
echo.
echo FEHLER: Installation der Frontend-Pakete fehlgeschlagen. Bitte die Meldung oben pruefen.
popd
pause
exit /b 1

:build_failed
echo.
echo FEHLER: Frontend-Build fehlgeschlagen. Bitte die Meldung oben pruefen.
echo        Tipp: Ordner frontend\node_modules loeschen und Start.bat erneut starten.
popd
pause
exit /b 1
