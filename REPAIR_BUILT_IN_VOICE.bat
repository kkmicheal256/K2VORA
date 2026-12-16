@echo off
setlocal
set "ROOT=%~dp0"
set "TARGET=%USERPROFILE%\K2VORA_App_Repair_20933_20099\k2vora"
if not exist "%TARGET%\app.py" (
  echo Could not find the K2VORA installation from the latest startup log:
  echo %TARGET%
  echo.
  echo Extract the COMPLETE Phase 89 package and run run_k2vora.bat from its folder,
  echo or edit TARGET in this repair script to match your installation folder.
  pause
  exit /b 2
)
if not exist "%ROOT%k2vora\app.py" (
  echo Repair source folder is missing. Extract the entire ZIP before running this file.
  pause
  exit /b 3
)
copy /Y "%ROOT%k2vora\app.py" "%TARGET%\app.py" >nul || goto :failed
copy /Y "%ROOT%k2vora\speech.py" "%TARGET%\speech.py" >nul || goto :failed
copy /Y "%ROOT%docs\PHASE89_BUILT_IN_VOICE_AND_AI_BOUNDARIES.md" "%TARGET%\..\docs\PHASE89_BUILT_IN_VOICE_AND_AI_BOUNDARIES.md" >nul 2>nul
 echo.
echo K2VORA built-in voice update installed.
echo Launch K2VORA, open Voice and Language Studio, then install the English offline model.
echo.
if exist "%TARGET%\..\.venv\Scripts\python.exe" (
  pushd "%TARGET%\.."
  "%TARGET%\..\.venv\Scripts\python.exe" -m k2vora
  popd
) else (
  pushd "%TARGET%\.."
  py -3 -m k2vora
  popd
)
exit /b %errorlevel%
:failed
echo File replacement failed. Close K2VORA and run this repair again.
pause
exit /b 4
