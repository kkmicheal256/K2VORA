@echo off
setlocal
cd /d "%~dp0"
py -3 scripts\download_public_bible_batch.py
set RESULT=%ERRORLEVEL%
echo.
if %RESULT% EQU 0 (
  echo Public Bible download batch completed.
) else (
  echo Some downloads failed. Check %%USERPROFILE%%\K2VORA\Bibles\public_bible_batch_download_report.json
)
pause
exit /b %RESULT%
