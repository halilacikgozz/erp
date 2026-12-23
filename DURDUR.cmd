@echo off
cd /d "%~dp0"
type nul > ".erp-stop-updates"
docker compose down
if errorlevel 1 echo Durdurma basarisiz. Yukaridaki hatayi kontrol edin.
echo.
pause
