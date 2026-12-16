@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PY=%CD%\.venv\Scripts\python.exe"
if not exist "%PY%" (
  where py >nul 2>nul
  if errorlevel 1 (echo Python 3.11 x64 is required. Install it from python.org. & exit /b 1)
  set "PY=py -3.11"
)
echo [1/6] Checking Python...
%PY% -c "import sys; assert sys.version_info >= (3,11) and sys.version_info < (3,13), sys.version; print(sys.version)"
if errorlevel 1 goto failed
echo [2/6] Installing dependencies...
%PY% -m pip install --upgrade pip
if errorlevel 1 goto failed
%PY% -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto failed
echo [3/6] Compiling source...
%PY% -m compileall -q k2vora
if errorlevel 1 goto failed
echo [4/6] Running automated tests...
set "PYTHONPATH=."
%PY% -m unittest discover -s tests -q
if errorlevel 1 goto failed
echo [5/6] Freezing K2VORA...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if not exist release mkdir release
%PY% -m PyInstaller --noconfirm --clean --windowed --onedir --name K2VORA --collect-all PySide6 --collect-all cv2 --collect-all sounddevice --collect-all vosk --collect-all keyring --add-data "assets;assets" tools\k2vora_entry.py
if errorlevel 1 goto failed
echo [6/6] Creating Windows installer...
where ISCC >nul 2>nul
if errorlevel 1 (
  echo PyInstaller application folder created: dist\K2VORA
  echo Install Inno Setup 6, add ISCC.exe to PATH, and rerun this script.
  exit /b 2
)
ISCC installer\K2VORA.iss
if errorlevel 1 goto failed
%PY% -c "import hashlib,pathlib; p=next(pathlib.Path('release').glob('K2VORA-Setup-*.exe')); print('Installer:',p.resolve()); print('SHA256:',hashlib.sha256(p.read_bytes()).hexdigest())"
if errorlevel 1 goto failed
echo SUCCESS: Windows installer created in release\
exit /b 0
:failed
echo BUILD FAILED. Read the first error above; no release should be published.
exit /b 1
