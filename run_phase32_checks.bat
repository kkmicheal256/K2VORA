@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Python environment not found. Run install.bat first.
  pause
  exit /b 2
)
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto failed
".venv\Scripts\python.exe" tools\windows_acceptance.py
if errorlevel 1 goto failed
echo.
echo PHASE 32 CHECKS COMPLETED.
pause
exit /b 0
:failed
echo.
echo CHECKS FAILED OR ARE BLOCKED. Review the output above.
pause
exit /b 1
