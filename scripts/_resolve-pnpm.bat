@echo off
REM Resolve working pnpm. Prefer npm-global over broken Corepack at E:\node\pnpm.cmd
set "DEERFLOW_PNPM="

if exist "%APPDATA%\npm\pnpm.cmd" (
  "%APPDATA%\npm\pnpm.cmd" --version >nul 2>&1
  if not errorlevel 1 set "DEERFLOW_PNPM=%APPDATA%\npm\pnpm.cmd"
)

if not defined DEERFLOW_PNPM if exist "%LOCALAPPDATA%\pnpm\pnpm.exe" (
  "%LOCALAPPDATA%\pnpm\pnpm.exe" --version >nul 2>&1
  if not errorlevel 1 set "DEERFLOW_PNPM=%LOCALAPPDATA%\pnpm\pnpm.exe"
)

if not defined DEERFLOW_PNPM (
  echo [DeerFlow] No working pnpm found.
  echo [DeerFlow] E:\node\pnpm Corepack is broken. Run:
  echo   npm.cmd install -g pnpm
  exit /b 1
)
exit /b 0
