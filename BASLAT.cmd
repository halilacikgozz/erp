@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows\BASLAT.ps1"
if errorlevel 1 echo Baslatma basarisiz. Yukaridaki hatayi kontrol edin.
echo.
pause
