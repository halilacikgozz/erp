$mutex = New-Object System.Threading.Mutex($false, 'Local\ERPWindowsUpdateWatcher')
if (-not $mutex.WaitOne(0)) { exit 0 }
try {
    while ($true) {
        if (Test-Path (Join-Path (Split-Path -Parent $PSScriptRoot) '.erp-stop-updates')) { break }
        & (Join-Path $PSScriptRoot 'GUNCELLE.ps1')
        Start-Sleep -Seconds 300
    }
} finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
