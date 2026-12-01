# NEURON

**Your Projects. Your Knowledge. One Intelligent Brain.**

NEURON is a local-first, offline-capable second brain built for macOS (Apple Silicon) and Google Antigravity.

## Architecture (Phase 1: Foundation & Architecture)

- **Desktop Shell**: Tauri 2 + React + TypeScript + Tailwind CSS + Framer Motion (`apps/desktop/`)
- **Backend API**: Python + FastAPI + Pydantic (`backend/`)
- **Persistence**: SQLite with WAL mode, Foreign Keys, FTS5 readiness, and versioned SQL migrations (`database/`)
- **Security**: Localhost-only binding (`127.0.0.1`), strict CORS origins, path traversal boundaries (`backend/security/`)
- **Resource Protection**: Lightweight `psutil` process/system monitoring (`backend/core/resource_monitor.py`)

## Quick Start

### 1. Run Backend
```bash
cd ~/Projects/NEURON
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

### 2. Run Desktop App (Dev)
```bash
cd ~/Projects/NEURON/apps/desktop
npm run tauri dev
```

### 3. Run Automated Tests
```bash
cd ~/Projects/NEURON
.venv/bin/pytest -v
```

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for full setup and architecture details.
