@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0..\Scripts\python.exe"
set "PYW=%~dp0..\Scripts\pythonw.exe"
if not exist "%PY%" set "PY=python"
if not exist "%PYW%" set "PYW=pythonw"
"%PY%" -c "import PySide6, fastapi, uvicorn, websockets, httpx, psutil" >nul 2>&1
if errorlevel 1 (
  echo First run: installing required packages ^(needs internet, one time only^)...
  "%PY%" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo Install failed. Check your internet connection and try again.
    pause
    exit /b 1
  )
)
start "" "%PYW%" run.py
