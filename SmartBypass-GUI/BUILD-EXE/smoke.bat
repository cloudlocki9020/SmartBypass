@echo off
rem ---------------------------------------------------------------------------
rem  SmartBypass - smoke test of the newest installer (double-click me)
rem
rem  Finds the newest SmartBypass-Setup-*.exe in Output\ (or ..\..\ or the
rem  current folder), installs it silently to a temp folder, runs the app on a
rem  test port, calls the panel API, checks the log, then uninstalls.
rem
rem  Usage:  smoke.bat                 -> newest Setup in Output\
rem          smoke.bat english         -> install with the English installer UI
rem          smoke.bat persian 11020   -> pick the panel port too
rem          smoke.bat --keep          -> keep the temp install for debugging
rem  Exit code: 0 = all green, 1 = something failed.
rem ---------------------------------------------------------------------------
setlocal enabledelayedexpansion
cd /d "%~dp0"

rem ---- 1) python? -----------------------------------------------------------
set PY=
where python >nul 2>nul && set PY=python
if "%PY%"=="" where py >nul 2>nul && set PY=py
if "%PY%"=="" (
  echo [X] Python not found. Install Python 3 and tick "Add python.exe to PATH".
  pause
  exit /b 1
)

if not exist "smoke-exe.py" (
  echo [X] smoke-exe.py not found next to this .bat.
  pause
  exit /b 1
)

rem ---- 2) newest SmartBypass-Setup-*.exe -----------------------------------
set SETUP=
for %%D in ("Output" "..\.." ".") do (
  for /f "delims=" %%F in ('dir /b /o-d "%%~D\SmartBypass-Setup-*.exe" 2^>nul') do (
    if "!SETUP!"=="" set SETUP=%%~D\%%F
  )
)
if "%SETUP%"=="" (
  echo [X] No SmartBypass-Setup-*.exe found in Output\ .
  echo     Run make-installer.bat first.
  pause
  exit /b 1
)
echo == Setup: %SETUP%

rem ---- 3) options: [persian|english] [port] [--keep] -----------------------
set EXTRA=
set LANGARG=
set PORTARG=
for %%A in (%*) do (
  if /i "%%~A"=="persian" set LANGARG=--lang persian
  if /i "%%~A"=="english" set LANGARG=--lang english
  if /i "%%~A"=="--keep" set EXTRA=%EXTRA% --keep
  if /i "%%~A"=="--no-log-check" set EXTRA=%EXTRA% --no-log-check
  echo %%~A| findstr /r "^[0-9][0-9]*$" >nul && set PORTARG=--port %%~A
)
if defined LANGARG set EXTRA=%EXTRA% %LANGARG%
if defined PORTARG set EXTRA=%EXTRA% %PORTARG%

echo == Running smoke test (this takes about a minute)...
%PY% smoke-exe.py --setup "%SETUP%" %EXTRA%
set RC=%ERRORLEVEL%

echo.
if "%RC%"=="0" (
  echo == SMOKE TEST PASSED  ^(all API paths green, log clean^)
) else (
  echo == SMOKE TEST FAILED  ^(exit code %RC% - see the red lines above^)
)
if not defined NO_PAUSE pause
exit /b %RC%
