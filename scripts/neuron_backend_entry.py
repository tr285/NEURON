"""Standalone PyInstaller entrypoint for the NEURON macOS backend sidecar."""

from __future__ import annotations

import os
import shutil
import signal
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import uvicorn


def _prepare_app_data_dir() -> None:
    """Ensure macOS App Support data directory exists and safely migrate seed DB if needed."""
    data_dir = Path(os.environ.get("NEURON_DATA_DIR") or (Path.home() / "Library" / "Application Support" / "com.tukaramgore.neuron"))
    data_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("NEURON_DATA_DIR", str(data_dir))

    target_db = Path(os.environ.get("NEURON_DB_PATH") or (data_dir / "neuron.db"))
    os.environ.setdefault("NEURON_DB_PATH", str(target_db))

    # Safe one-time copy from workspace data/neuron.db if target_db does not exist yet
    if not target_db.exists():
        seed_candidates = [
            os.environ.get("NEURON_SEED_DB_PATH"),
            str(Path.home() / "Projects" / "NEURON" / "data" / "neuron.db"),
        ]
        for cand in seed_candidates:
            if cand and Path(cand).is_file():
                backups_dir = data_dir / "backups"
                backups_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                shutil.copy2(cand, backups_dir / f"neuron.db.seed.{stamp}.bak")
                shutil.copy2(cand, target_db)
                break


def _start_parent_watchdog() -> None:
    """Exit cleanly if the owning Tauri parent process terminates unexpectedly."""
    raw = os.environ.get("NEURON_PARENT_PID", "").strip()
    if not raw.isdigit():
        return
    parent_pid = int(raw)

    def _watch() -> None:
        while True:
            time.sleep(0.5)
            try:
                os.kill(parent_pid, 0)
            except ProcessLookupError:
                os.kill(os.getpid(), signal.SIGTERM)
                time.sleep(2.0)
                os._exit(0)
            except PermissionError:
                pass

    threading.Thread(target=_watch, daemon=True, name="neuron-parent-watchdog").start()


def main() -> None:
    _prepare_app_data_dir()
    _start_parent_watchdog()
    from backend.main import app  # noqa: E402

    host = os.environ.get("NEURON_HOST", "127.0.0.1")
    port = int(os.environ.get("NEURON_PORT", "8765"))
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
