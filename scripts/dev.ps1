# TradeTribunal — Local development startup script (Windows PowerShell)
# Starts the FastAPI backend and Vite dashboard in parallel.
# Usage: .\scripts\dev.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

# Load .env if present
if (Test-Path "$Root\.env") {
    Get-Content "$Root\.env" | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
            [Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim(), "Process")
        }
    }
    Write-Host "[dev] Loaded .env" -ForegroundColor Green
}

Write-Host "[dev] Starting backend (uvicorn) and dashboard (vite)..." -ForegroundColor Cyan

# Start backend
$backend = Start-Process -NoNewWindow -PassThru -FilePath "uv" `
    -ArgumentList "run", "uvicorn", "main:app", "--reload", "--port", "8000" `
    -WorkingDirectory $Root

# Start dashboard (npm.cmd is required on Windows — npm alone is a shell script)
$dashboard = Start-Process -NoNewWindow -PassThru -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory "$Root\dashboard"

Write-Host "[dev] Backend PID: $($backend.Id)  |  Dashboard PID: $($dashboard.Id)" -ForegroundColor Green
Write-Host "[dev] Press Ctrl+C to stop both processes." -ForegroundColor Yellow

try {
    Wait-Process -Id $backend.Id, $dashboard.Id
} finally {
    foreach ($proc in @($backend, $dashboard)) {
        if (!$proc.HasExited) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        }
    }
    Write-Host "[dev] All processes stopped." -ForegroundColor Red
}
