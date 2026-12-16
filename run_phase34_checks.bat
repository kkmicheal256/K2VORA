@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo K2VORA virtual environment not found. Run run_k2vora.bat or repair_k2vora_environment.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m compileall -q k2vora tests
if errorlevel 1 goto failed
set PYTHONPATH=.
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto failed
echo Phase 34 checks completed.
pause
exit /b 0
:failed
echo Phase 34 checks failed. Review the output above.
pause
exit /b 1
