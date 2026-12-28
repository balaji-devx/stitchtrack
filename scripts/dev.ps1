$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$ApiDir = Join-Path $RepoRoot "apps\api"
$WebDir = Join-Path $RepoRoot "apps\web"

& (Join-Path $PSScriptRoot "database.ps1") -Action start
& (Join-Path $PSScriptRoot "database.ps1") -Action migrate
& (Join-Path $PSScriptRoot "database.ps1") -Action seed

Write-Host "Starting StitchTrack API (http://localhost:8000) and Web UI (http://localhost:5173)..."

$apiProc = Start-Process -FilePath (Join-Path $ApiDir ".venv\Scripts\uvicorn.exe") `
    -ArgumentList "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload" `
    -WorkingDirectory $ApiDir -PassThru

$webProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory $WebDir -PassThru

Write-Host "API PID: $($apiProc.Id) | Web PID: $($webProc.Id)"
Write-Host "Press Ctrl+C to stop development servers."

try {
    while (-not $apiProc.HasExited -and -not $webProc.HasExited) {
        Start-Sleep -Seconds 2
    }
} finally {
    if (-not $apiProc.HasExited) { Stop-Process -Id $apiProc.Id -Force -ErrorAction SilentlyContinue }
    if (-not $webProc.HasExited) { Stop-Process -Id $webProc.Id -Force -ErrorAction SilentlyContinue }
}
