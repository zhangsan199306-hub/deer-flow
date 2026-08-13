@echo off
setlocal EnableExtensions
cd /d "%~dp0.."
set "LOG=%~dp0startup-debug.log"

echo ===== [%DATE% %TIME%] dev.bat =====>> "%LOG%"
echo [DeerFlow] Starting backend + frontend in two windows...

start "DeerFlow Backend" cmd /k "%~dp0start-backend.bat"
timeout /t 2 /nobreak >nul
start "DeerFlow Frontend" cmd /k "%~dp0start-frontend.bat"

echo.
echo Backend:  http://127.0.0.1:8001
echo Frontend: http://127.0.0.1:3000
echo Log:      scripts\startup-debug.log
echo Close each window to stop that service.
endlocal
