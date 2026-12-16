@echo off
setlocal
cd /d "%~dp0"
if not exist "logs" mkdir "logs"
python tools\windows_acceptance.py > logs\phase31_acceptance.log 2>&1
set RESULT=%ERRORLEVEL%
type logs\phase31_acceptance.log
 echo.
if not "%RESULT%"=="0" (
  echo Phase 31 acceptance did not pass. Review logs\phase31_acceptance.log.
) else (
  echo Phase 31 desktop smoke checks passed.
)
pause
exit /b %RESULT%
