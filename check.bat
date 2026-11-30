@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0..\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" tools\check_setup.py
pause
