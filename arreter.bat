@echo off
setlocal
set ROOT=%~dp0

echo Arret de Grafana...
taskkill /IM grafana.exe /F >nul 2>&1

echo Arret de PostgreSQL...
"%ROOT%tools\pgsql\bin\pg_ctl.exe" -D "%ROOT%tools\pgdata" stop -m fast

echo.
echo Tout est arrete.
timeout /t 3 >nul
