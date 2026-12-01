#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

RUN_DIR="$ROOT_DIR/data/.run"
mkdir -p "$RUN_DIR"

BACKEND_PORT=8765
FRONTEND_PORT=1420

is_neuron_vite() {
  local pid="$1"
  local cmd
  cmd="$(ps -p "$pid" -o command= 2>/dev/null || true)"
  [[ "$cmd" == *"$ROOT_DIR/apps/desktop"* && "$cmd" == *"vite"* ]]
}

is_neuron_uvicorn() {
  local pid="$1"
  local cmd
  cmd="$(ps -p "$pid" -o command= 2>/dev/null || true)"
  [[ "$cmd" == *"uvicorn"* && "$cmd" == *"backend.main:app"* ]]
}

OWNED_BACKEND_PID=""

cleanup() {
  if [[ -n "$OWNED_BACKEND_PID" ]]; then
    echo "Stopping NEURON Backend (PID $OWNED_BACKEND_PID)..."
    kill "$OWNED_BACKEND_PID" 2>/dev/null || true
    rm -f "$RUN_DIR/backend.pid"
  fi
}
trap cleanup EXIT INT TERM

EXISTING_BACKEND_PID="$(lsof -tiTCP:$BACKEND_PORT -sTCP:LISTEN 2>/dev/null | head -n1 || true)"
if [[ -n "$EXISTING_BACKEND_PID" ]]; then
  if is_neuron_uvicorn "$EXISTING_BACKEND_PID"; then
    echo "Reusing running NEURON Backend (PID $EXISTING_BACKEND_PID) on http://127.0.0.1:$BACKEND_PORT"
  else
    echo "ERROR: Port $BACKEND_PORT is occupied by non-NEURON process (PID $EXISTING_BACKEND_PID)."
    exit 1
  fi
else
  echo "Starting NEURON Backend on http://127.0.0.1:$BACKEND_PORT ..."
  .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port "$BACKEND_PORT" &
  OWNED_BACKEND_PID=$!
  echo "$OWNED_BACKEND_PID" > "$RUN_DIR/backend.pid"
fi

for _ in {1..40}; do
  if curl -sf "http://127.0.0.1:$BACKEND_PORT/api/v1/health" >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done

echo "Launching NEURON Desktop App (Tauri 2)..."
cd "$ROOT_DIR/apps/desktop"

EXISTING_VITE_PID="$(lsof -tiTCP:$FRONTEND_PORT -sTCP:LISTEN 2>/dev/null | head -n1 || true)"
if [[ -n "$EXISTING_VITE_PID" ]]; then
  if is_neuron_vite "$EXISTING_VITE_PID"; then
    echo "Detected running NEURON Vite server (PID $EXISTING_VITE_PID); connecting Tauri without spawning duplicate Vite."
    npx tauri dev --config '{"build":{"beforeDevCommand":""}}'
    exit 0
  else
    echo "ERROR: Port $FRONTEND_PORT is occupied by non-NEURON process (PID $EXISTING_VITE_PID)."
    exit 1
  fi
fi

npm run tauri dev
