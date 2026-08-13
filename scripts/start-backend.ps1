# DeerFlow — start Gateway (port 8001)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:PYTHONPATH = Join-Path $Root "backend"

Write-Host "[DeerFlow] Gateway  http://127.0.0.1:8001" -ForegroundColor Cyan
Write-Host "[DeerFlow] root: $Root"

uvicorn app.gateway.main:app --app-dir backend --host 0.0.0.0 --port 8001 --reload
