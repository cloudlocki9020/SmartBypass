@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw smartbypass_gui.pyw
  exit /b
)
where pyw >nul 2>nul
if %errorlevel%==0 (
  start "" pyw -3 smartbypass_gui.pyw
  exit /b
)
echo Python 3.9 or newer is required.
echo Install it from https://www.python.org/downloads/  (tick "Add python.exe to PATH"), then run this file again.
pause
