@echo off
setlocal
set ROOT=%~dp0
cd /d "%ROOT%"

echo ============================================================
echo   RECHARGEMENT COMPLET DE L'ENTREPOT
echo ============================================================
echo.

echo [1/3] Verification de PostgreSQL...
"%ROOT%tools\pgsql\bin\pg_ctl.exe" -D "%ROOT%tools\pgdata" status >nul 2>&1
if errorlevel 1 (
    "%ROOT%tools\pgsql\bin\pg_ctl.exe" -D "%ROOT%tools\pgdata" -l "%ROOT%logs\postgres.log" -o "-p 5434" -w -t 60 start
)

echo [2/3] Telechargement des sources...
python etl\01_download.py
if errorlevel 1 goto :err

echo.
echo [3/3] ETL : nettoyage, transformation, chargement...
python etl\02_etl.py --reinit
if errorlevel 1 goto :err

echo.
echo Application des vues d'analyse...
"%ROOT%tools\pgsql\bin\psql.exe" -h 127.0.0.1 -p 5434 -U postgres -d dw_accidents -q -f "%ROOT%sql\02_vues.sql"

echo.
echo ============================================================
echo   RECHARGEMENT TERMINE
echo ============================================================
echo.
pause
exit /b 0

:err
echo.
echo /!\ ERREUR pendant le rechargement.
pause
exit /b 1
