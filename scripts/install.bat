@echo off
setlocal EnableExtensions
cd /d "%~dp0.."
set "LOG=%~dp0startup-debug.log"

echo ===== [%DATE% %TIME%] install start =====>> "%LOG%"

echo [DeerFlow] Installing backend...
pip install -e backend >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [DeerFlow] Backend install FAILED. See scripts\startup-debug.log
  exit /b 1
)

echo [DeerFlow] Installing frontend...
call "%~dp0_resolve-pnpm.bat"
if errorlevel 1 exit /b 1
echo [DeerFlow] using pnpm: %DEERFLOW_PNPM%
echo using pnpm=%DEERFLOW_PNPM%>> "%LOG%"

pushd frontend
call "%DEERFLOW_PNPM%" install >> "%LOG%" 2>&1
set "ERR=%ERRORLEVEL%"
popd
if not "%ERR%"=="0" (
  echo [DeerFlow] Frontend install FAILED. See scripts\startup-debug.log
  exit /b %ERR%
)

echo [DeerFlow] Install OK.
echo ===== install ok =====>> "%LOG%"
endlocal
