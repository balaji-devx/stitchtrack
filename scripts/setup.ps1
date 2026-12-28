$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$ApiDir = Join-Path $RepoRoot "apps\api"
$WebDir = Join-Path $RepoRoot "apps\web"

Write-Host "=== StitchTrack Setup ==="

# 1. Python virtual environment
Push-Location $ApiDir
try {
    if (-not (Test-Path ".venv\Scripts\python.exe")) {
        if (Get-Command uv -ErrorAction SilentlyContinue) {
            & uv venv --python 3.12 .venv
            & uv pip install --python .venv\Scripts\python.exe -e ".[dev]"
        } else {
            & python -m venv .venv
            & .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
        }
    }

    # 2. .env generation from .env.example if missing
    $EnvFile = Join-Path $RepoRoot ".env"
    if (-not (Test-Path $EnvFile)) {
        $vapidOut = & .\.venv\Scripts\python.exe -c "from app.notifications.vapid import generate_vapid_keypair; pub, priv = generate_vapid_keypair(); print(pub); print(priv)"
        $sec = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(40))"
        $content = Get-Content (Join-Path $RepoRoot ".env.example") -Raw
        $content = $content -replace "replace-with-a-long-random-secret-key-at-least-32-chars", $sec
        $content = $content -replace "replace-with-dev-postgres-password", "stitchtrack_dev_password"
        $content = $content -replace "replace-with-vapid-public-key", $vapidOut[0]
        $content = $content -replace "replace-with-vapid-private-key", $vapidOut[1]
        [System.IO.File]::WriteAllText($EnvFile, $content, [System.Text.Encoding]::UTF8)
        Write-Host "Created .env with local development keys."
    }
} finally {
    Pop-Location
}

# 3. Frontend dependencies
Push-Location $WebDir
try {
    if (-not (Test-Path "node_modules")) {
        & npm install
    }
} finally {
    Pop-Location
}

# 4. PostgreSQL, migrations, and dev seed
& (Join-Path $PSScriptRoot "database.ps1") -Action start
& (Join-Path $PSScriptRoot "database.ps1") -Action migrate
& (Join-Path $PSScriptRoot "database.ps1") -Action seed

Write-Host "Setup complete. Run .\scripts\dev.ps1 to launch StitchTrack."
