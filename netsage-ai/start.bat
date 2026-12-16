@echo off
REM NetSage AI - one-command setup and run (Windows).
REM Usage: double-click start.bat, or run it from Command Prompt.
cd /d "%~dp0"

echo === NetSage AI setup ===

if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo Installing dependencies (first run only, this may take a minute)...
pip install -q -r requirements.txt

if not exist ".env" (
    echo Creating .env from .env.example - Mock AI mode, no API key needed...
    copy .env.example .env
)

echo Seeding database...
python seed_database.py

echo.
echo === Starting NetSage AI ===
echo Open this in your browser once it says "Application startup complete":
echo.
echo     http://localhost:8000
echo.
echo (Press Ctrl+C to stop the server)
echo.

cd backend
..\venv\Scripts\uvicorn.exe main:app --port 8000
