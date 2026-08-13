@echo off
setlocal
call "%~dp0_resolve-pnpm.bat"
if errorlevel 1 exit /b 1
call "%DEERFLOW_PNPM%" %*
exit /b %ERRORLEVEL%
