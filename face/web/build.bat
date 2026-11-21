@echo off
cd /d "%~dp0"
if not exist node_modules (
    echo Installing dependencies...
    call npm install
)
echo Building Nova UI...
call npm run build
if %errorlevel% neq 0 (
    echo Build failed.
    exit /b 1
)
echo Done. The UI is in face\web\dist.