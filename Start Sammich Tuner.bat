@echo off
cd /d "%~dp0"
rem Opens Sammich Tuner in its own window (no console). Use --browser for a normal browser tab.
where pyw >nul 2>nul
if %errorlevel%==0 (
  start "" pyw -3 sammich_tuner.py %*
  exit /b 0
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw sammich_tuner.py %*
  exit /b 0
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 sammich_tuner.py %*
  exit /b 0
)
echo Python 3 was not found. Install it with:  winget install Python.Python.3.13
pause
