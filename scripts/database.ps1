param(
    [ValidateSet("start", "stop", "status", "migrate", "seed")]
    [string]$Action = "start"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$PgRoot = Join-Path $RepoRoot ".postgres-local"
$PgBin = Join-Path $PgRoot "pgsql\bin"
$PgData = Join-Path $PgRoot "data"
$PgLog = Join-Path $PgRoot "postgres.log"
$PgZip = Join-Path $PgRoot "postgresql-16.8-1-windows-x64-binaries.zip"
$PgUrl = "https://get.enterprisedb.com/postgresql/postgresql-16.8-1-windows-x64-binaries.zip"

$DbUser = if ($env:POSTGRES_USER) { $env:POSTGRES_USER } else { "stitchtrack" }
$DbPass = if ($env:POSTGRES_PASSWORD) { $env:POSTGRES_PASSWORD } else { "stitchtrack_dev_password" }
$DbName = if ($env:POSTGRES_DB) { $env:POSTGRES_DB } else { "stitchtrack" }
$DbPort = if ($env:POSTGRES_PORT) { $env:POSTGRES_PORT } else { "5432" }

function Test-PortListening([int]$Port) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return $null -ne $conn
}

function Ensure-PortablePostgres {
    if (-not (Test-Path (Join-Path $PgBin "pg_ctl.exe"))) {
        New-Item -ItemType Directory -Force -Path $PgRoot | Out-Null
        if (-not (Test-Path $PgZip)) {
            Write-Host "Downloading PostgreSQL 16.8 portable Windows binaries..."
            if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
                & curl.exe -L --fail --retry 3 -o $PgZip $PgUrl
            } else {
                Invoke-WebRequest -Uri $PgUrl -OutFile $PgZip
            }
        }
        Write-Host "Extracting PostgreSQL 16.8 binaries..."
        if (Get-Command tar.exe -ErrorAction SilentlyContinue) {
            & tar.exe -xf $PgZip -C $PgRoot
        } else {
            Expand-Archive -Path $PgZip -DestinationPath $PgRoot -Force
        }
        if (Test-Path $PgZip) {
            Remove-Item $PgZip -Force
        }
    }

    if (-not (Test-Path (Join-Path $PgData "PG_VERSION"))) {
        Write-Host "Initializing PostgreSQL data cluster..."
        $pwFile = Join-Path $PgRoot "pgpass.tmp"
        [System.IO.File]::WriteAllText($pwFile, "$DbPass`n", [System.Text.Encoding]::ASCII)
        try {
            & (Join-Path $PgBin "initdb.exe") -D $PgData -U postgres --auth=scram-sha-256 --pwfile=$pwFile -E UTF8 --locale=C | Out-Null
        } finally {
            Remove-Item $pwFile -Force -ErrorAction SilentlyContinue
        }
    }
}

function Ensure-DatabaseAndUser {
    $env:PGPASSWORD = $DbPass
    $psql = Join-Path $PgBin "psql.exe"
    if (-not (Test-Path $psql)) {
        $sysPsql = Get-Command psql -ErrorAction SilentlyContinue
        if ($sysPsql) { $psql = $sysPsql.Source } else { return }
    }

    $roleExists = & $psql -h localhost -p $DbPort -U postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='$DbUser'" 2>$null
    if ($roleExists -ne "1") {
        & $psql -h localhost -p $DbPort -U postgres -c "CREATE USER $DbUser WITH PASSWORD '$DbPass' CREATEDB;" | Out-Null
    }
    $dbExists = & $psql -h localhost -p $DbPort -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DbName'" 2>$null
    if ($dbExists -ne "1") {
        & $psql -h localhost -p $DbPort -U postgres -c "CREATE DATABASE $DbName OWNER $DbUser;" | Out-Null
    }
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
}

switch ($Action) {
    "start" {
        if (Test-PortListening -Port ([int]$DbPort)) {
            Write-Host "PostgreSQL is already listening on port $DbPort."
            Ensure-DatabaseAndUser
            exit 0
        }
        if (Get-Command docker -ErrorAction SilentlyContinue) {
            if (Test-Path (Join-Path $RepoRoot "docker-compose.yml")) {
                Write-Host "Starting PostgreSQL via Docker Compose..."
                Push-Location $RepoRoot
                try {
                    & docker compose up -d postgres
                    exit 0
                } finally {
                    Pop-Location
                }
            }
        }
        Ensure-PortablePostgres
        Write-Host "Starting local PostgreSQL 16 on port $DbPort..."
        & (Join-Path $PgBin "pg_ctl.exe") -D $PgData -l $PgLog -o "-p $DbPort" start
        Start-Sleep -Seconds 2
        Ensure-DatabaseAndUser
        Write-Host "PostgreSQL started successfully on localhost:$DbPort ($DbName)."
    }
    "stop" {
        if (Test-Path (Join-Path $PgBin "pg_ctl.exe")) {
            & (Join-Path $PgBin "pg_ctl.exe") -D $PgData stop -m fast
        }
    }
    "status" {
        if (Test-PortListening -Port ([int]$DbPort)) {
            Write-Host "PostgreSQL is running on port $DbPort."
        } else {
            Write-Host "PostgreSQL is NOT running on port $DbPort."
        }
    }
    "migrate" {
        $apiDir = Join-Path $RepoRoot "apps\api"
        $alembic = Join-Path $apiDir ".venv\Scripts\alembic.exe"
        Push-Location $apiDir
        try {
            & $alembic upgrade head
        } finally {
            Pop-Location
        }
    }
    "seed" {
        $apiDir = Join-Path $RepoRoot "apps\api"
        $python = Join-Path $apiDir ".venv\Scripts\python.exe"
        Push-Location $apiDir
        try {
            & $python -m app.db.seed
        } finally {
            Pop-Location
        }
    }
}
