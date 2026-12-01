"""Phase 13 Autonomous Build Manager."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from backend.coding.execution_engine import ExecutionEngine
from database.connection import DatabaseManager


class BuildManager:
    """Detects build systems, runs approved builds, diagnoses errors, and tracks history."""

    def __init__(self, db_manager: DatabaseManager, execution_engine: ExecutionEngine) -> None:
        self.db_manager = db_manager
        self.execution_engine = execution_engine

    def detect_build_system(self, workspace_root: Path) -> dict[str, str]:
        if (workspace_root / "package.json").exists():
            return {"build_system": "npm", "command": "npm run build"}
        if (workspace_root / "Cargo.toml").exists():
            return {"build_system": "cargo", "command": "cargo build"}
        if (workspace_root / "go.mod").exists():
            return {"build_system": "go", "command": "go build ./..."}
        if (workspace_root / "pyproject.toml").exists() or any(workspace_root.glob("*.py")):
            return {"build_system": "python", "command": "python3 -m compileall -q ."}
        return {"build_system": "unknown", "command": ""}

    def diagnose_failure(self, output: str) -> str:
        low = output.lower()
        if "modulenotfounderror" in low or "no module named" in low:
            return "Missing Python dependency or module import path."
        if "syntaxerror" in low:
            return "Python syntax error detected in source files."
        if "ts" in low and "error ts" in low:
            return "TypeScript compilation error detected."
        if "cannot find module" in low:
            return "Missing Node/npm dependency or incorrect import path."
        return "Build command exited with non-zero status; inspect stderr/stdout."

    def run_build(
        self,
        *,
        project_id: str,
        workspace_root: Path,
        command: str | None = None,
        user_approved: bool = False,
    ) -> dict[str, Any]:
        detected = self.detect_build_system(workspace_root)
        cmd = command or detected["command"]
        build_sys = detected["build_system"]
        if not cmd:
            return {
                "project_id": project_id,
                "build_system": build_sys,
                "status": "skipped",
                "diagnosis": "No supported build system detected.",
            }

        res = self.execution_engine.run_command(
            command=cmd,
            workspace_root=workspace_root,
            project_id=project_id,
            user_approved=user_approved,
            timeout_seconds=120,
        )
        status = "passed" if res.exit_code == 0 else "failed"
        diagnosis = None if status == "passed" else self.diagnose_failure(res.stdout + "\n" + res.stderr)
        bid = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO project_builds (
                    id, project_id, build_system, command, status, exit_code,
                    stdout, stderr, diagnosis, duration_ms
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    bid,
                    project_id,
                    build_sys,
                    cmd,
                    status,
                    res.exit_code,
                    res.stdout,
                    res.stderr,
                    diagnosis,
                    res.duration_ms,
                ),
            )
        return {
            "id": bid,
            "project_id": project_id,
            "build_system": build_sys,
            "command": cmd,
            "status": status,
            "exit_code": res.exit_code,
            "stdout": res.stdout,
            "stderr": res.stderr,
            "diagnosis": diagnosis,
            "duration_ms": res.duration_ms,
        }

    def list_builds(self, project_id: str, limit: int = 20) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM project_builds WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                (project_id, limit),
            ).fetchall()
        return [dict(r) for r in rows]
