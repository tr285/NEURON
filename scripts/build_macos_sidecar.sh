#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

BIN_DIR="$ROOT_DIR/apps/desktop/src-tauri/binaries"
mkdir -p "$BIN_DIR"

echo "Building NEURON ARM64 backend sidecar via PyInstaller..."
.venv/bin/pyinstaller \
  --noconfirm \
  --clean \
  --onefile \
  --name "neuron-backend-aarch64-apple-darwin" \
  --distpath "$BIN_DIR" \
  --workpath "$ROOT_DIR/build/pyinstaller" \
  --specpath "$ROOT_DIR/build" \
  --paths "$ROOT_DIR" \
  --add-data "$ROOT_DIR/database/migrations:database/migrations" \
  --collect-submodules backend \
  --collect-submodules database \
  --collect-submodules shared \
  --collect-all tree_sitter \
  --collect-all tree_sitter_javascript \
  --collect-all tree_sitter_typescript \
  --collect-all tree_sitter_java \
  --hidden-import uvicorn.logging \
  --hidden-import uvicorn.loops.auto \
  --hidden-import uvicorn.protocols.http.auto \
  --hidden-import uvicorn.protocols.websockets.auto \
  --hidden-import uvicorn.lifespan.on \
  "$ROOT_DIR/scripts/neuron_backend_entry.py"

chmod +x "$BIN_DIR/neuron-backend-aarch64-apple-darwin"
echo "Sidecar built: $BIN_DIR/neuron-backend-aarch64-apple-darwin"
ls -lh "$BIN_DIR/neuron-backend-aarch64-apple-darwin"
