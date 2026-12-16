@echo off
cd /d "%~dp0"
python -m compileall -q k2vora tests
if errorlevel 1 goto failed
python -m pytest -q
if errorlevel 1 goto failed
echo.
echo PHASE 35 CHECKS PASSED
echo This does not replace Windows phone, Wi-Fi, stream, or microphone acceptance.
pause
exit /b 0
:failed
echo.
echo PHASE 35 CHECKS FAILED
pause
exit /b 1
