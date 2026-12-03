@echo off
setlocal
set ROOT=%~dp0
cd /d "%ROOT%"

echo ============================================================
echo   PROJET BI - SECURITE ROUTIERE  ^|  Demarrage
echo ============================================================
echo.

echo [1/3] PostgreSQL (port 5434)...
"%ROOT%tools\pgsql\bin\pg_ctl.exe" -D "%ROOT%tools\pgdata" status >nul 2>&1
if errorlevel 1 (
    "%ROOT%tools\pgsql\bin\pg_ctl.exe" -D "%ROOT%tools\pgdata" -l "%ROOT%logs\postgres.log" -o "-p 5434" -w -t 60 start
) else (
    echo       deja demarre
)
echo.

echo [2/3] Grafana (port 3000)...
netstat -ano | findstr ":3000 " | findstr LISTENING >nul 2>&1
if errorlevel 1 (
    start "Grafana" /min "%ROOT%grafana\bin\grafana.exe" server --homepath "%ROOT%grafana"
) else (
    echo       deja demarre
)
echo.

echo [3/3] Ouverture du navigateur...
timeout /t 12 /nobreak >nul
start "" "http://localhost:3000/d/p2-accidents"

echo.
echo ============================================================
echo   Tableau de bord : http://localhost:3000/d/p2-accidents
echo   Identifiants    : admin / admin
echo   Base de donnees : localhost:5434 / dw_accidents / postgres
echo ============================================================
echo.
pause
