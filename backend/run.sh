#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ ! -d ".venv" ]]; then
  echo "Virtual env not found. Run: python3.11 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

source .venv/bin/activate

if lsof -ti :8000 >/dev/null 2>&1; then
  echo "Port 8000 is in use. Stopping existing process..."
  lsof -ti :8000 | xargs kill -9 2>/dev/null || true
  sleep 1
fi

echo "Starting backend at http://localhost:8000"
echo "Swagger docs: http://localhost:8000/docs"
exec uvicorn app.main:app --reload --port 8000
