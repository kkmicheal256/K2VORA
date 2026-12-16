@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run run_k2vora.bat once before installing optional features.
  pause
  exit /b 1
)
call .venv\Scripts\python.exe -m pip install -r requirements-optional.txt
pause
