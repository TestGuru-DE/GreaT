@echo off
rem G.R.E.A.T.: GREAT_PORT und GREAT_HOST fuer die Startskripte bestimmen.
rem Aufruf mit "call tools\great-env.bat" im Projektordner (setzt die Variablen im Aufrufer).
rem Vorrang: gesetzte Umgebungsvariable, dann Zeile in .env, sonst Standard (8000 / 127.0.0.1).
set "_GREAT_ENV_PORT="
set "_GREAT_ENV_HOST="
if exist ".env" for /f "usebackq eol=# tokens=1,* delims==" %%a in (".env") do (
  if /i "%%a"=="GREAT_PORT" set "_GREAT_ENV_PORT=%%~b"
  if /i "%%a"=="GREAT_HOST" set "_GREAT_ENV_HOST=%%~b"
)
if not defined GREAT_PORT if defined _GREAT_ENV_PORT set "GREAT_PORT=%_GREAT_ENV_PORT%"
if not defined GREAT_HOST if defined _GREAT_ENV_HOST set "GREAT_HOST=%_GREAT_ENV_HOST%"
if not defined GREAT_PORT set "GREAT_PORT=8000"
if not defined GREAT_HOST set "GREAT_HOST=127.0.0.1"
set "_GREAT_ENV_PORT="
set "_GREAT_ENV_HOST="
exit /b 0
