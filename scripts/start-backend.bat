@echo off
setlocal EnableExtensions
cd /d "%~dp0.."
set "LOG=%~dp0startup-debug.log"
set "PYTHONPATH=%CD%\backend"

echo ===== [%DATE% %TIME%] backend start =====>> "%LOG%"
echo cwd=%CD%>> "%LOG%"
echo PYTHONPATH=%PYTHONPATH%>> "%LOG%"

echo [DeerFlow] Gateway  http://127.0.0.1:8001
echo [DeerFlow] root: %CD%
echo [DeerFlow] log: scripts\startup-debug.log
echo.

uvicorn app.gateway.main:app --app-dir backend --host 0.0.0.0 --port 8001 --reload
set "ERR=%ERRORLEVEL%"
echo ===== backend exit %ERR% =====>> "%LOG%"
exit /b %ERR%
