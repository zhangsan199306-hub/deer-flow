# DeerFlow — start backend + frontend in two new PowerShell windows
$ErrorActionPreference = "Stop"
$Scripts = $PSScriptRoot

Write-Host "[DeerFlow] 启动后端 + 前端（两个窗口）" -ForegroundColor Cyan

Start-Process powershell -ArgumentList @(
  "-NoExit", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $Scripts "start-backend.ps1")
)
Start-Sleep -Seconds 2
Start-Process powershell -ArgumentList @(
  "-NoExit", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $Scripts "start-frontend.ps1")
)

Write-Host "后端: http://127.0.0.1:8001"
Write-Host "前端: http://127.0.0.1:3000"
Write-Host "关闭对应窗口即可停止服务。"
