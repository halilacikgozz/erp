param([switch]$Watch)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if ($Watch) {
    $watchMutex = New-Object System.Threading.Mutex($false, 'Local\ERPWindowsUpdateWatcher')
    if (-not $watchMutex.WaitOne(0)) { return }
    try {
        while (-not (Test-Path (Join-Path $root '.erp-stop-updates'))) {
            & $PSCommandPath
            Start-Sleep -Seconds 300
        }
    } finally {
        $watchMutex.ReleaseMutex()
        $watchMutex.Dispose()
    }
    return
}
$repo = 'halilacikgozz/erp'
$versionFile = Join-Path $root '.erp-version'
$logFile = Join-Path $root 'guncelleme.log'

function Log($message) {
    Add-Content -Path $logFile -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $message"
}

$mutex = New-Object System.Threading.Mutex($false, 'Local\ERPWindowsUpdate')
if (-not $mutex.WaitOne(0)) { return }
try {
    $remote = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/commits/main" -Headers @{ 'User-Agent' = 'ERP-Windows-Updater' } -TimeoutSec 20
    $sha = [string]$remote.sha
    if ($sha -notmatch '^[0-9a-f]{40}$') { throw 'GitHub gecersiz commit kimligi dondurdu.' }
    $current = if (Test-Path $versionFile) { (Get-Content $versionFile -Raw).Trim() } else { '' }
    if ($sha -eq $current) { return }

    $work = Join-Path $env:TEMP ("erp-update-" + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        $archive = Join-Path $work 'source.zip'
        Invoke-WebRequest -Uri "https://api.github.com/repos/$repo/zipball/$sha" -Headers @{ 'User-Agent' = 'ERP-Windows-Updater' } -OutFile $archive -TimeoutSec 120
        Expand-Archive -Path $archive -DestinationPath (Join-Path $work 'unpacked')
        $source = Get-ChildItem (Join-Path $work 'unpacked') -Directory | Select-Object -First 1
        if (-not $source -or -not (Test-Path (Join-Path $source.FullName 'compose.yaml')) -or
            -not (Test-Path (Join-Path $source.FullName 'core/settings.py'))) {
            throw 'Indirilen kaynak paketi eksik.'
        }

        $backup = Join-Path $work 'backup'
        New-Item -ItemType Directory -Path $backup | Out-Null
        $items = @('core', 'windows', 'BASLAT.cmd', 'DURDUR.cmd', '.dockerignore', 'Dockerfile', 'compose.yaml', 'requirements.txt', 'manage.py', 'WINDOWS_KURULUM.md')
        foreach ($item in $items) {
            if (Test-Path (Join-Path $root $item)) {
                Copy-Item (Join-Path $root $item) (Join-Path $backup $item) -Recurse -Force
            }
        }

        $db = (docker compose ps -q db).Trim()
        if (-not $db) { throw 'Veritabani konteyneri bulunamadi.' }
        $dbDump = '/tmp/erp-auto-update.dump'
        docker exec $db pg_dump -U erp -Fc -f $dbDump erp
        if ($LASTEXITCODE -ne 0) { throw 'Veritabani yedegi alinamadi.' }
        $backupDir = Join-Path $root 'update-backups'
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
        $localDump = Join-Path $backupDir ("erp-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.dump')
        docker cp "${db}:$dbDump" $localDump
        if ($LASTEXITCODE -ne 0) { throw 'Veritabani yedegi kopyalanamadi.' }
        docker exec $db rm -f $dbDump | Out-Null
        Log "Yedek: $localDump"

        try {
            foreach ($item in $items) {
                $target = Join-Path $root $item
                $new = Join-Path $source.FullName $item
                if (Test-Path $new) {
                    if (Test-Path $target) { Remove-Item $target -Recurse -Force }
                    Copy-Item $new $target -Recurse -Force
                }
            }
            docker compose up --build -d
            if ($LASTEXITCODE -ne 0) { throw 'Yeni Docker surumu baslatilamadi.' }
            $ready = $false
            for ($i = 0; $i -lt 30; $i++) {
                try {
                    $response = Invoke-WebRequest -Uri 'http://127.0.0.1:8005/giris/' -UseBasicParsing -TimeoutSec 3
                    if ($response.StatusCode -eq 200) { $ready = $true; break }
                } catch { Start-Sleep -Seconds 2 }
            }
            if (-not $ready) { throw 'Yeni surum HTTP yaniti vermedi.' }
            Set-Content -Path $versionFile -Value $sha -Encoding ascii
            Log "Guncellendi: $sha"
        } catch {
            Log "Guncelleme basarisiz: $_"
            foreach ($item in $items) {
                $old = Join-Path $backup $item
                $target = Join-Path $root $item
                if (Test-Path $old) {
                    if (Test-Path $target) { Remove-Item $target -Recurse -Force }
                    Copy-Item $old $target -Recurse -Force
                }
            }
            docker compose up --build -d | Out-Null
            throw
        }
    } finally {
        Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
    }
} catch {
    Log "Hata: $_"
    return
} finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
