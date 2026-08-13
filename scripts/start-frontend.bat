@echo off
setlocal EnableExtensions
cd /d "%~dp0..\frontend"
set "LOG=%~dp0startup-debug.log"

echo ===== [%DATE% %TIME%] frontend start =====>> "%LOG%"
echo cwd=%CD%>> "%LOG%"

call "%~dp0_resolve-pnpm.bat"
if errorlevel 1 (
  echo resolve-pnpm failed>> "%LOG%"
  pause
  exit /b 1
)

echo [DeerFlow] Frontend  http://127.0.0.1:3000
echo [DeerFlow] using: %DEERFLOW_PNPM%
echo using pnpm=%DEERFLOW_PNPM%>> "%LOG%"
echo.

call "%DEERFLOW_PNPM%" dev
set "ERR=%ERRORLEVEL%"
echo ===== frontend exit %ERR% =====>> "%LOG%"
if not "%ERR%"=="0" pause
exit /b %ERR%
