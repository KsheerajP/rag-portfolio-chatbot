#!/usr/bin/env bash
# Start the RAG portfolio chatbot — backend + frontend in one terminal.
# Ctrl+C stops both cleanly.

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

cyan()  { printf "\033[36m%s\033[0m\n" "$*"; }
green() { printf "\033[32m%s\033[0m\n" "$*"; }
red()   { printf "\033[31m%s\033[0m\n" "$*"; }
gray()  { printf "\033[90m%s\033[0m\n" "$*"; }

# --- preflight checks ---
if [[ ! -f "$PROJECT_ROOT/.env" ]]; then
  red "Missing .env at $PROJECT_ROOT/.env"
  echo "Copy .env.example and fill in OPENAI_API_KEY, GITHUB_PAT, GITHUB_USERNAME."
  exit 1
fi

if [[ ! -d "$BACKEND_DIR/.venv" ]]; then
  red "Backend venv not found at $BACKEND_DIR/.venv"
  echo "Create it once with:"
  echo "  cd backend && python3.11 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  cyan "Installing frontend dependencies (first run only)..."
  (cd "$FRONTEND_DIR" && npm install)
fi

# --- free orphaned ports from prior runs ---
free_port() {
  local port="$1"
  local pids
  pids=$(lsof -ti ":$port" 2>/dev/null || true)
  if [[ -n "$pids" ]]; then
    gray "Port $port is in use by PID(s) $pids — killing leftover process(es)."
    echo "$pids" | xargs kill -9 2>/dev/null || true
    sleep 1
  fi
}
free_port 8000
free_port 5173

# --- cleanup on exit ---
PIDS=()
cleanup() {
  echo
  gray "Stopping services..."
  for pid in "${PIDS[@]}"; do
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
    fi
  done
  # give them a moment, then force-kill stragglers
  sleep 1
  for pid in "${PIDS[@]}"; do
    if kill -0 "$pid" 2>/dev/null; then
      kill -9 "$pid" 2>/dev/null || true
    fi
  done
  green "Stopped."
  exit 0
}
trap cleanup INT TERM

# --- start backend ---
cyan "Starting backend on http://localhost:8000 ..."
(
  cd "$BACKEND_DIR"
  # shellcheck disable=SC1091
  source .venv/bin/activate
  exec uvicorn main:app --host 0.0.0.0 --port 8000 --reload 2>&1 | sed -u 's/^/[backend] /'
) &
PIDS+=($!)

# --- start frontend ---
cyan "Starting frontend on http://localhost:5173 ..."
(
  cd "$FRONTEND_DIR"
  exec npm run dev 2>&1 | sed -u 's/^/[frontend] /'
) &
PIDS+=($!)

echo
green "Both services starting. Open http://localhost:5173 in your browser."
gray "Press Ctrl+C to stop."
echo

# Poll children. If any dies, clean up the rest.
while true; do
  for pid in "${PIDS[@]}"; do
    if ! kill -0 "$pid" 2>/dev/null; then
      red "A service exited unexpectedly. Stopping the rest..."
      cleanup
    fi
  done
  sleep 2
done
