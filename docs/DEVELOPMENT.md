# NEURON — Development Guide

## Prerequisites (macOS Apple Silicon)

- Python 3.11+ (tested with Python 3.13.9 in `.venv`)
- Node.js 20+ and npm (tested with Node v22.23.5, npm 11.19.0)
- Rust & Cargo (tested with rustc 1.96.0, cargo 1.96.0)
- Xcode Command Line Tools (`/Library/Developer/CommandLineTools`)

## Installation

### 1. Backend Virtual Environment
```bash
cd ~/Projects/NEURON
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

### 2. Desktop Frontend Dependencies
```bash
cd ~/Projects/NEURON/apps/desktop
npm install
```

## Running NEURON

### Option A: Combined Launch Script
```bash
cd ~/Projects/NEURON
./scripts/dev.sh
```

### Option B: Manual Terminals

**Terminal 1 — FastAPI Backend (`127.0.0.1:8765`):**
```bash
cd ~/Projects/NEURON
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

**Terminal 2 — Tauri 2 Desktop App:**
```bash
cd ~/Projects/NEURON/apps/desktop
npm run tauri dev
```

## Running Tests

### Backend & Database Tests
```bash
cd ~/Projects/NEURON
.venv/bin/pytest -v
```

### Frontend Typecheck & Production Bundle
```bash
cd ~/Projects/NEURON/apps/desktop
npm run build
```

### Tauri Rust Check
```bash
cd ~/Projects/NEURON/apps/desktop/src-tauri
cargo check
```
