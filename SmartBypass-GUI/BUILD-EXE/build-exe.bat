@echo off
setlocal
cd /d "%~dp0"
rem ============================================================
rem  ساخت SmartBypass.exe (پوشه‌ای، بدون نیاز به Python برای کاربر نهایی)
rem  این فایل را روی ویندوزِ دارای Python 3.9+ اجرا کنید.
rem    build-exe.bat          -> اجرای عادی
rem    build-exe.bat admin    -> exe همیشه با Administrator اجرا شود (برای TUN و kill switch راحت‌تر)
rem ============================================================
set ADMINFLAG=
if /i "%~1"=="admin" set ADMINFLAG=--uac-admin

where python >nul 2>nul
if errorlevel 1 (
  echo Python not found. Install Python 3.9+ from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^).
  pause & exit /b 1
)
python -m pip install --upgrade pyinstaller || ( echo pip install failed & pause & exit /b 1 )

rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
copy /y ..\smartbypass.py . >nul
copy /y ..\logo.png . >nul
copy /y ..\smartbypass_gui.pyw . >nul

python -m PyInstaller --noconfirm --clean --onedir --windowed %ADMINFLAG% ^
  --name SmartBypass --icon icon.ico ^
  --add-data "logo.png;." ^
  --collect-submodules encodings ^
  --hidden-import pystray --hidden-import pystray._win32 ^
  --collect-all pystray --collect-all PIL ^
  smartbypass_gui.pyw
if errorlevel 1 ( echo Build failed & pause & exit /b 1 )

del smartbypass.py smartbypass_gui.pyw logo.png 2>nul
echo.
echo OK: dist\SmartBypass\SmartBypass.exe
echo Next: install Inno Setup 6 (https://jrsoftware.org/isinfo.php) and run  make-installer.bat
pause
