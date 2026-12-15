@echo off
setlocal

if "%GREAT_PORT%"=="" set GREAT_PORT=8000
rem Netzwerk: Standard nur dieser Rechner. Fuer Zugriff aus dem Netz GREAT_HOST=0.0.0.0 setzen
rem (Umgebungsvariable oder Zeile GREAT_HOST=0.0.0.0 in .env).
if "%GREAT_HOST%"=="" if exist .env for /f "tokens=1,* delims==" %%a in ('findstr /b /c:"GREAT_HOST=" .env') do set GREAT_HOST=%%b
if "%GREAT_HOST%"=="" set GREAT_HOST=127.0.0.1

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

cd /d %~dp0

echo [1/3] Baue Frontend fuer Port 8000...
pushd frontend
call npm run build
if errorlevel 1 exit /b 1
popd

echo [2/3] Starte Vite Dev-Server in separatem Fenster...
start "GREAT Frontend Dev (Port 5173) - Fenster schliessen zum Stoppen" cmd /k "cd /d %~dp0frontend && npm run dev"

timeout /t 2 /nobreak >nul

echo [3/3] Starte FastAPI Backend (dieses Fenster)...
echo.
set PYTHONPATH=src
python -m uvicorn app.main:app --app-dir src --host %GREAT_HOST% --port %GREAT_PORT% --reload
