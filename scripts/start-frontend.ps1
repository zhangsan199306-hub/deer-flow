# DeerFlow — start Frontend (port 3000)
# Prefer %APPDATA%\npm\pnpm.cmd — E:\node\pnpm (Corepack) is broken on this machine.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Frontend = Join-Path $Root "frontend"
$Log = Join-Path $PSScriptRoot "startup-debug.log"
Set-Location $Frontend

function Resolve-PnpmCmd {
  $candidates = @(
    (Join-Path $env:APPDATA "npm\pnpm.cmd"),
    (Join-Path $env:LOCALAPPDATA "pnpm\pnpm.exe")
  )
  foreach ($c in $candidates) {
    if (-not (Test-Path $c)) { continue }
    try {
      & $c --version 2>$null | Out-Null
      if ($LASTEXITCODE -eq 0 -or $?) { return $c }
    } catch { }
  }
  throw "找不到可用的 pnpm。请执行: npm.cmd install -g pnpm"
}

$pnpmCmd = Resolve-PnpmCmd
Add-Content $Log ("===== frontend ps1 $(Get-Date -Format o) using=$pnpmCmd =====")
Write-Host "[DeerFlow] Frontend  http://127.0.0.1:3000" -ForegroundColor Cyan
Write-Host "[DeerFlow] using: $pnpmCmd"

& $pnpmCmd dev
