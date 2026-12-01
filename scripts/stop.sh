#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT_DIR/data/.run"

stop_if_neuron() {
  local pid="$1"
  local label="$2"
  local pattern="$3"
  if [[ -z "$pid" ]]; then
    return
  fi
  local cmd
  cmd="$(ps -p "$pid" -o command= 2>/dev/null || true)"
  if [[ -n "$cmd" && "$cmd" == *"$pattern"* ]]; then
    echo "Stopping NEURON $label (PID $pid)..."
    kill "$pid" 2>/dev/null || true
    sleep 0.5
    if ps -p "$pid" >/dev/null 2>&1; then
      kill -9 "$pid" 2>/dev/null || true
    fi
  fi
}

if [[ -f "$RUN_DIR/backend.pid" ]]; then
  stop_if_neuron "$(cat "$RUN_DIR/backend.pid")" "Backend" "backend.main:app"
  rm -f "$RUN_DIR/backend.pid"
fi

if [[ -f "$RUN_DIR/vite.pid" ]]; then
  stop_if_neuron "$(cat "$RUN_DIR/vite.pid")" "Vite" "vite"
  rm -f "$RUN_DIR/vite.pid"
fi

# Also check port listeners owned by this NEURON workspace
for port in 8765 1420; do
  pid="$(lsof -tiTCP:$port -sTCP:LISTEN 2>/dev/null | head -n1 || true)"
  if [[ -n "$pid" ]]; then
    cmd="$(ps -p "$pid" -o command= 2>/dev/null || true)"
    if [[ "$port" == "8765" && "$cmd" == *"backend.main:app"* ]]; then
      stop_if_neuron "$pid" "Backend ($port)" "backend.main:app"
    elif [[ "$port" == "1420" && "$cmd" == *"$ROOT_DIR/apps/desktop"* ]]; then
      stop_if_neuron "$pid" "Vite ($port)" "vite"
    else
      echo "Skipping non-NEURON process on port $port (PID $pid)."
    fi
  fi
done

echo "Port check after stop:"
lsof -nP -iTCP:1420 -iTCP:8765 -sTCP:LISTEN 2>/dev/null || echo "Ports 1420 and 8765 are released."
