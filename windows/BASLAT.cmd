@echo off
cd /d "%~dp0.."
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0BASLAT.ps1"
if errorlevel 1 (
  echo.
  echo Baslatma basarisiz. Yukaridaki hata mesajini kontrol edin.
)
echo.
pause
