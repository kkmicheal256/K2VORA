@echo off
setlocal
cd /d "%~dp0"
echo K2VORA 0.70.0 Windows release builder
echo This builds an installer on this Windows computer; it does not publish it online.
call build_windows_installer.bat
if errorlevel 1 exit /b 1
echo.
echo When the installer exists in release\, upload it to your public HTTPS release page.
echo Create a QR code pointing to that public download page, not to this local file.
pause
