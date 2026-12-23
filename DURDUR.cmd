@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows\DURDUR.ps1"
if errorlevel 1 echo Durdurma basarisiz. Yukaridaki hatayi kontrol edin.
echo.
pause
