@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0..\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -c "import PySide6, fastapi, uvicorn, websockets, httpx" >nul 2>&1
if errorlevel 1 (
  echo Installing required packages...
  "%PY%" -m pip install -r requirements.txt
)
"%PY%" run.py --console
pause
