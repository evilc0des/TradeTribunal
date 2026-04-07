#!/usr/bin/env bash
# TradeTribunal — Local development startup script (Linux / macOS)
# Starts the FastAPI backend and Vite dashboard in parallel.
# Usage: ./scripts/dev.sh

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# Load .env if present
if [ -f "$ROOT/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    source "$ROOT/.env"
    set +a
    echo "[dev] Loaded .env"
fi

cleanup() {
    echo "[dev] Stopping processes..."
    kill "$BACKEND_PID" "$DASHBOARD_PID" 2>/dev/null || true
    wait "$BACKEND_PID" "$DASHBOARD_PID" 2>/dev/null || true
    echo "[dev] All processes stopped."
}
trap cleanup EXIT INT TERM

echo "[dev] Starting backend (uvicorn) and dashboard (vite)..."

uv run uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

(cd "$ROOT/dashboard" && npm run dev) &
DASHBOARD_PID=$!

echo "[dev] Backend PID: $BACKEND_PID  |  Dashboard PID: $DASHBOARD_PID"
echo "[dev] Press Ctrl+C to stop both processes."

wait
