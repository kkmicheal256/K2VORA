@echo off
setlocal
cd /d "%~dp0"
echo This removes only the project's .venv folder. It does NOT delete your Bible library,
echo songs, service plans, recordings, API credentials, or database in your user profile.
echo.
choice /M "Rebuild the K2VORA Python environment now"
if errorlevel 2 exit /b 0
if exist ".venv" rmdir /s /q ".venv"
if exist ".venv" (
  echo ERROR: Could not remove .venv. Close Python/K2VORA and retry.
  pause
  exit /b 1
)
call "%~dp0run_k2vora.bat"
endlocal
