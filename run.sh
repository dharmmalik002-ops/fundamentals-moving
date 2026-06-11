#!/usr/bin/env bash
# CatalystDesk — one-command local launch.
# Backend: http://localhost:8000   Frontend: http://localhost:3000
set -euo pipefail
cd "$(dirname "$0")"

if [ -f .env ]; then
  set -a; source .env; set +a
fi

if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
  echo "⚠ ANTHROPIC_API_KEY not set — running in heuristic analysis mode."
  echo "  Put ANTHROPIC_API_KEY=sk-ant-... in a .env file for full Claude analysis."
fi

# --- backend ---------------------------------------------------------------
if [ ! -d backend/.venv ]; then
  echo "Creating Python venv + installing backend deps..."
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -q -r backend/requirements.txt
fi

echo "Starting backend on :8000 ..."
(cd backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000) &
BACKEND_PID=$!

# --- frontend --------------------------------------------------------------
if [ ! -d frontend/node_modules ]; then
  echo "Installing frontend deps..."
  (cd frontend && npm install --no-audit --no-fund)
fi

echo "Starting frontend on :3000 ..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

trap 'kill $BACKEND_PID $FRONTEND_PID 2>/dev/null' EXIT INT TERM
echo
echo "  CatalystDesk →  http://localhost:3000"
echo "  API docs     →  http://localhost:8000/docs"
echo
wait
