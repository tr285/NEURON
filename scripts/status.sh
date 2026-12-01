#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== NEURON Runtime Status ==="
BACKEND_PID="$(lsof -tiTCP:8765 -sTCP:LISTEN 2>/dev/null | head -n1 || true)"
FRONTEND_PID="$(lsof -tiTCP:1420 -sTCP:LISTEN 2>/dev/null | head -n1 || true)"

if [[ -n "$BACKEND_PID" ]]; then
  HEALTH="$(curl -sf http://127.0.0.1:8765/api/v1/health || echo '{"status":"unreachable"}')"
  echo "Backend (8765): RUNNING (PID $BACKEND_PID) — $HEALTH"
else
  echo "Backend (8765): STOPPED"
fi

if [[ -n "$FRONTEND_PID" ]]; then
  CODE="$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:1420 || echo "000")"
  echo "Frontend (1420): RUNNING (PID $FRONTEND_PID) — HTTP $CODE (http://127.0.0.1:1420)"
else
  echo "Frontend (1420): STOPPED"
fi

if [[ -f "$ROOT_DIR/data/neuron.db" ]]; then
  DB_SIZE="$(ls -lh "$ROOT_DIR/data/neuron.db" | awk '{print $5}')"
  echo "Database: $ROOT_DIR/data/neuron.db ($DB_SIZE)"
else
  echo "Database: NOT FOUND"
fi
