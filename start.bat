@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Create the .venv environment and install requirements first. See README.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m alembic upgrade head
if errorlevel 1 (
    pause
    exit /b 1
)
if not defined UVICORN_PORT set "UVICORN_PORT=8000"
echo Chat: http://127.0.0.1:%UVICORN_PORT%/
echo API:  http://127.0.0.1:%UVICORN_PORT%/docs
".venv\Scripts\python.exe" -m uvicorn app.main:app --no-access-log
if errorlevel 1 pause
