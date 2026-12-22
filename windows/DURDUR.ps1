$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType File -Path '.erp-stop-updates' -Force | Out-Null
docker compose down
if ($LASTEXITCODE -ne 0) { throw 'Servisler durdurulamadi.' }
