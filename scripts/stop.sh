#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT_DIR/data/.run"

stop_pid_graceful() {
  local pid="$1"
  local label="$2"
  if [[ -z "$pid" ]]; then
    return
  fi
  echo "Stopping NEURON $label (PID $pid)..."
  kill -TERM "$pid" 2>/dev/null || true
  for _ in 1 2 3 4 5 6; do
    if ! ps -p "$pid" >/dev/null 2>&1; then
      return
    fi
    sleep 0.5
  done
  if ps -p "$pid" >/dev/null 2>&1; then
    echo "Force-stopping NEURON $label (PID $pid)..."
    kill -KILL "$pid" 2>/dev/null || true
    sleep 0.3
  fi
}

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
    stop_pid_graceful "$pid" "$label"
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

# Also check port listeners owned by NEURON (uvicorn dev or packaged neuron-backend)
for port in 8765 1420; do
  pids="$(lsof -tiTCP:$port -sTCP:LISTEN 2>/dev/null || true)"
  for pid in $pids; do
    cmd="$(ps -p "$pid" -o command= 2>/dev/null || true)"
    if [[ "$port" == "8765" && ( "$cmd" == *"backend.main:app"* || "$cmd" == *"neuron-backend"* ) ]]; then
      stop_pid_graceful "$pid" "Backend ($port)"
    elif [[ "$port" == "1420" && "$cmd" == *"$ROOT_DIR/apps/desktop"* ]]; then
      stop_pid_graceful "$pid" "Vite ($port)"
    else
      echo "Skipping non-NEURON process on port $port (PID $pid): $cmd"
    fi
  done
done

echo "Port check after stop:"
remaining="$(lsof -nP -iTCP:1420 -iTCP:8765 -sTCP:LISTEN 2>/dev/null || true)"
if [[ -n "$remaining" ]]; then
  echo "$remaining"
  echo "ERROR: Ports 1420 and/or 8765 are still in use." >&2
  exit 1
fi

echo "Ports 1420 and 8765 are released."
