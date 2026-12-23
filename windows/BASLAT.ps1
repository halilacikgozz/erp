$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
Remove-Item '.erp-stop-updates' -ErrorAction SilentlyContinue

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker Desktop kurulu degil. Docker Desktop kurup yeniden deneyin.'
}
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    $desktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (-not (Test-Path $desktop)) { throw 'Docker Desktop bulunamadi.' }
    Start-Process $desktop
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 3
        docker info *> $null
        if ($LASTEXITCODE -eq 0) { break }
    }
    if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop hazir olmadi.' }
}

if (-not (Test-Path .env)) {
    $bytes = New-Object byte[] 48
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    $key = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    "ERP_SECRET_KEY=$key`nERP_BIND_IP=127.0.0.1" | Set-Content -Path .env -Encoding ascii
}

docker compose up --build -d
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose baslatilamadi.' }
docker compose ps

$ok = $false
for ($i = 0; $i -lt 30; $i++) {
    try {
        $response = Invoke-WebRequest -Uri 'http://127.0.0.1:8005/giris/' -UseBasicParsing -TimeoutSec 3
        if ($response.StatusCode -eq 200) { $ok = $true; break }
    } catch { Start-Sleep -Seconds 2 }
}
if (-not $ok) { throw 'Servis HTTP 200 vermedi. docker compose logs web komutuyla gunlugu inceleyin.' }
Write-Host 'ERP hazir: http://127.0.0.1:8005/giris/'
$startUrl = 'http://127.0.0.1:8005/giris/'
try {
    $setup = Invoke-WebRequest -Uri 'http://127.0.0.1:8005/ilk-kurulum/' -UseBasicParsing -TimeoutSec 3
    if ($setup.StatusCode -eq 200) { $startUrl = 'http://127.0.0.1:8005/ilk-kurulum/' }
} catch { }
Start-Process $startUrl
Start-Process powershell.exe -WindowStyle Hidden -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + (Join-Path $PSScriptRoot 'GUNCELLE.ps1') + '"'), '-Watch')
