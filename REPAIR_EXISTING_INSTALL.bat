@echo off
setlocal EnableExtensions
 title K2VORA Startup Repair
set "SOURCE=%~dp0k2vora\voice_modes.py"
set "TARGET=%USERPROFILE%\K2VORA_App_Repair_18869_10082\k2vora"
if not exist "%SOURCE%" (
  echo Repair file is missing. Extract the entire repair ZIP before running this file.
  pause
  exit /b 2
)
if not exist "%TARGET%\app.py" (
  if exist "%~dp0k2vora\app.py" set "TARGET=%~dp0k2vora"
)
if not exist "%TARGET%\app.py" (
  echo Could not find the installed K2VORA application folder.
  echo Expected: %USERPROFILE%\K2VORA_App_Repair_18869_10082\k2vora
  echo Please extract the COMPLETE Phase 87 project and run its launcher instead.
  pause
  exit /b 3
)
copy /Y "%SOURCE%" "%TARGET%\voice_modes.py" >nul
if errorlevel 1 (
  echo Could not update K2VORA. Close the application and run this repair again.
  pause
  exit /b 4
)
echo Startup compatibility fix installed successfully.
echo Starting K2VORA...
set "APPROOT=%TARGET%\.."
if exist "%APPROOT%\.venv\Scripts\python.exe" (
  "%APPROOT%\.venv\Scripts\python.exe" -m k2vora
) else if exist "%USERPROFILE%\K2VORA\.venv\Scripts\python.exe" (
  "%USERPROFILE%\K2VORA\.venv\Scripts\python.exe" -m k2vora
) else (
  py -3 -m k2vora
)
if errorlevel 1 (
  echo K2VORA reported another startup error. Check %%USERPROFILE%%\K2VORA\logs\startup.log
  pause
  exit /b 5
)
endlocal
