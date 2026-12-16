@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM K2VORA startup launcher. The --installed flag prevents recursive recopying.
for %%I in ("%~dp0.") do set "SOURCE_DIR=%%~fI"
set "DATA_DIR=%USERPROFILE%\K2VORA"
set "LOG_DIR=%DATA_DIR%\logs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%" >nul 2>nul
set "LOG=%LOG_DIR%\startup.log"

REM A copied installation starts directly; it must never copy itself again.
if /I "%~1"=="--installed" goto installed_setup

set "TARGET_DIR=%USERPROFILE%\K2VORA_App"
REM Never overwrite a possibly locked/permission-protected previous installation.
if exist "%TARGET_DIR%" set "TARGET_DIR=%USERPROFILE%\K2VORA_App_Repair_%RANDOM%_%RANDOM%"

>"%LOG%" echo K2VORA startup log - %DATE% %TIME%
>>"%LOG%" echo Source folder: [%SOURCE_DIR%]
>>"%LOG%" echo Target folder: [%TARGET_DIR%]
>>"%LOG%" echo User data folder: [%DATA_DIR%]

echo.
echo ============================================================
echo  K2VORA - STARTUP AND AUTOMATIC REPAIR
echo ============================================================
echo Diagnostic log: %LOG%
echo.

REM Re-create the small dependency manifest if ZIP extraction omitted it.
if not exist "%SOURCE_DIR%\requirements.txt" (
  echo Repairing missing requirements.txt...
  >"%SOURCE_DIR%\requirements.txt" echo PySide6^>=6.7
  >>"%SOURCE_DIR%\requirements.txt" echo opencv-python^>=4.9
  >>"%SOURCE_DIR%\requirements.txt" echo sounddevice^>=0.4.6
  >>"%SOURCE_DIR%\requirements.txt" echo numpy^>=1.26
  >>"%SOURCE_DIR%\requirements.txt" echo Pillow^>=10.0
  >>"%SOURCE_DIR%\requirements.txt" echo vosk^>=0.3.45
  >>"%SOURCE_DIR%\requirements.txt" echo websocket-client^>=1.8
  >>"%LOG%" echo Re-created missing source requirements.txt automatically.
)
if not exist "%SOURCE_DIR%\requirements.txt" (
  >>"%LOG%" echo ERROR: Could not recreate requirements.txt.
  echo ERROR: Could not repair dependency manifest.
  goto failed
)

echo Preparing K2VORA in: %TARGET_DIR%
mkdir "%TARGET_DIR%" >>"%LOG%" 2>&1
if errorlevel 1 (
  >>"%LOG%" echo ERROR: Could not create target folder.
  goto failed
)
>>"%LOG%" echo Copying project files...
xcopy "%SOURCE_DIR%\*" "%TARGET_DIR%\" /E /I /H /Y /C >>"%LOG%" 2>&1
if errorlevel 2 (
  >>"%LOG%" echo ERROR: XCOPY could not copy one or more files. Fresh target: [%TARGET_DIR%].
  echo ERROR: Project copy failed. See startup log.
  goto failed
)
if not exist "%TARGET_DIR%\requirements.txt" copy /Y "%SOURCE_DIR%\requirements.txt" "%TARGET_DIR%\requirements.txt" >>"%LOG%" 2>&1
if not exist "%TARGET_DIR%\requirements.txt" (
  >>"%LOG%" echo ERROR: requirements.txt missing in target after copy.
  echo ERROR: Could not place requirements.txt in application folder.
  goto failed
)
echo Project copy verified. Starting K2VORA...
call "%TARGET_DIR%\run_k2vora.bat" --installed
set "CHILD_RC=!ERRORLEVEL!"
echo.
echo K2VORA application returned: !CHILD_RC!
echo Diagnostic log: %LOG%
pause
exit /b !CHILD_RC!

:installed_setup
set "TARGET_DIR=%SOURCE_DIR%"
>"%LOG%" echo K2VORA startup log - %DATE% %TIME%
>>"%LOG%" echo Installed folder: [%TARGET_DIR%]
>>"%LOG%" echo User data folder: [%DATA_DIR%]
cd /d "%TARGET_DIR%"
if not exist "requirements.txt" (
  >>"%LOG%" echo ERROR: requirements.txt not found in working directory [%CD%].
  echo ERROR: requirements.txt is missing in %CD%.
  goto failed
)
where py >nul 2>nul
if errorlevel 1 (
  >>"%LOG%" echo ERROR: Python Launcher py.exe not found.
  echo ERROR: Install 64-bit Python 3.11+ with Python Launcher.
  goto failed
)
py -3 -c "import sys; print(sys.version); raise SystemExit(0 if sys.version_info >= (3,11) and sys.maxsize > 2**32 else 1)" >>"%LOG%" 2>&1
if errorlevel 1 (
  >>"%LOG%" echo ERROR: Python 3.11+ 64-bit check failed.
  echo ERROR: K2VORA needs 64-bit Python 3.11 or newer.
  goto failed
)
set "VENV_PY=%CD%\.venv\Scripts\python.exe"
if exist "!VENV_PY!" (
  "!VENV_PY!" -c "import sys,pip; print(sys.version); print('pip',pip.__version__)" >>"%LOG%" 2>&1
  if errorlevel 1 (
    echo Repairing damaged Python environment...
    rmdir /s /q ".venv" >>"%LOG%" 2>&1
  )
)
if not exist "!VENV_PY!" (
  echo Creating Python environment...
  py -3 -m venv ".venv" >>"%LOG%" 2>&1
  if errorlevel 1 (
    >>"%LOG%" echo ERROR: Python virtual environment creation failed.
    goto failed
  )
)
echo Checking pip and installing dependencies...
"!VENV_PY!" -m ensurepip --upgrade >>"%LOG%" 2>&1
if errorlevel 1 (
  >>"%LOG%" echo ERROR: ensurepip failed.
  goto failed
)
"!VENV_PY!" -m pip install --upgrade pip setuptools wheel >>"%LOG%" 2>&1
if errorlevel 1 (
  >>"%LOG%" echo ERROR: pip tools installation failed.
  goto failed
)
"!VENV_PY!" -m pip install -r "%TARGET_DIR%\requirements.txt" >>"%LOG%" 2>&1
if errorlevel 1 (
  >>"%LOG%" echo ERROR: requirements installation failed.
  goto failed
)
"!VENV_PY!" -c "import k2vora; print('K2VORA package check: OK')" >>"%LOG%" 2>&1
if errorlevel 1 (
  >>"%LOG%" echo ERROR: import k2vora failed.
  goto failed
)
REM Verify that the actual Qt GUI runtime and its platform plugins load.
set "QT_QPA_PLATFORM=offscreen"
"!VENV_PY!" "%TARGET_DIR%\tools\check_pyside6.py" >>"%LOG%" 2>&1
set "QT_QPA_PLATFORM="
if errorlevel 1 (
  >>"%LOG%" echo ERROR: PySide6 Qt runtime check failed.
  echo ERROR: PySide6 could not initialize. See the startup log.
  goto failed
)
echo Starting K2VORA studio...
>>"%LOG%" echo Launching application at %DATE% %TIME%
"!VENV_PY!" -m k2vora >>"%LOG%" 2>&1
set "APP_RC=!ERRORLEVEL!"
>>"%LOG%" echo Application exit code: !APP_RC!
if not "!APP_RC!"=="0" type "%LOG%"
echo.
echo K2VORA has closed. Exit code: !APP_RC!
echo Diagnostic log: %LOG%
pause
exit /b !APP_RC!

:failed
echo.
echo ================= STARTUP DIAGNOSTICS =================
type "%LOG%"
echo =========================================================
echo K2VORA could not start. This window will remain open.
echo Send the log file: %LOG%
pause
exit /b 1
