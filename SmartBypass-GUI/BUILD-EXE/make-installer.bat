@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\SmartBypass\SmartBypass.exe" ( echo Run build-exe.bat first. & pause & exit /b 1 )
set ISCC=
for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe") do if exist %%P set ISCC=%%~P
if "%ISCC%"=="" ( echo Inno Setup 6 not found. Install it from https://jrsoftware.org/isinfo.php & pause & exit /b 1 )
"%ISCC%" smartbypass.iss
if errorlevel 1 ( echo Installer build failed & pause & exit /b 1 )
echo.
echo OK: Output\SmartBypass-Setup-3.41.exe
echo      (fa/en UI + light/dark, choices saved to %%APPDATA%%\SmartBypassInstaller.ini)
pause
