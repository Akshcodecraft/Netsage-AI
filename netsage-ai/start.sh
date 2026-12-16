#!/bin/bash
# NetSage AI - one-command setup and run (Mac/Linux).
# Usage: ./start.sh
set -e
cd "$(dirname "$0")"

echo "=== NetSage AI setup ==="

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

echo "Installing dependencies (first run only, this may take a minute)..."
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
    echo "Creating .env from .env.example (Mock AI mode - no API key needed)..."
    cp .env.example .env
fi

echo "Seeding database..."
python seed_database.py

echo ""
echo "=== Starting NetSage AI ==="
echo "Open this in your browser once it says 'Application startup complete':"
echo ""
echo "    http://localhost:8000"
echo ""
echo "(Press Ctrl+C to stop the server)"
echo ""

cd backend
exec ../venv/bin/uvicorn main:app --port 8000
