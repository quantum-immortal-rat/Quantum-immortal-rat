$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
& $pythonPath scripts\start_local_postgres.py
if ($LASTEXITCODE -ne 0) { throw 'Local PostgreSQL could not start.' }
$listener = Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue
if (-not $listener) {
    Start-Process -FilePath $pythonPath -ArgumentList '-m','uvicorn','backend.app:app','--host','127.0.0.1','--port','8000','--no-access-log' -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput '.data\api.stdout.log' -RedirectStandardError '.data\api.stderr.log' | Out-Null
}
$processes = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'"
foreach ($module in @('backend.worker','quantum.dashboard_sync')) {
    $existing = $processes | Where-Object { $_.CommandLine -match [regex]::Escape($pythonPath) -and $_.CommandLine -match [regex]::Escape($module) }
    if (-not $existing) {
        $logName = $module.Replace('.','-')
        Start-Process -FilePath $pythonPath -ArgumentList '-m',$module -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput ".data\$logName.stdout.log" -RedirectStandardError ".data\$logName.stderr.log" | Out-Null
    }
}
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    try {
        $health = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2
        if ($health.service -eq 'immortal-rat') {
            Write-Output 'IMMORTAL RAT ready: http://127.0.0.1:8000'
            exit 0
        }
    } catch { Start-Sleep -Milliseconds 500 }
}
throw 'The API did not become ready. Check .data/api.stderr.log.'
