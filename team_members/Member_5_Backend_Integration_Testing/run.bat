@echo off
REM One-click launcher for Windows: double-click this file.
cd /d "%~dp0"

where py >nul 2>nul && (set PY=py) || (where python >nul 2>nul && (set PY=python) || (
  echo Python 3.10+ is required. Install it from https://www.python.org/downloads/
  pause & exit /b 1))

if not exist .venv (
  echo Setting up ^(first run only^)...
  %PY% -m venv .venv || (pause & exit /b 1)
)
call .venv\Scripts\activate.bat

fc /b requirements.txt .venv\requirements.stamp >nul 2>nul
if errorlevel 1 (
  python -m pip install --quiet --upgrade pip
  python -m pip install --quiet -r requirements.txt || (pause & exit /b 1)
  copy /y requirements.txt .venv\requirements.stamp >nul
)

set BREADFAST_OPEN_BROWSER=1
python app.py
pause
