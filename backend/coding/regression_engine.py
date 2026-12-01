"""Phase 13 Regression Intelligence Engine."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any

from backend.coding.execution_engine import ExecutionEngine
from database.connection import DatabaseManager

PASSED_RE = re.compile(r"(\d+)\s+passed")
FAILED_RE = re.compile(r"(\d+)\s+failed")


def _parse_pytest_counts(output: str) -> tuple[int, int]:
    p = int(PASSED_RE.search(output).group(1)) if PASSED_RE.search(output) else 0
    f = int(FAILED_RE.search(output).group(1)) if FAILED_RE.search(output) else 0
    return p, f


class RegressionEngine:
    """Records test baselines and detects regressions after code modifications."""

    def __init__(self, db_manager: DatabaseManager, execution_engine: ExecutionEngine) -> None:
        self.db_manager = db_manager
        self.execution_engine = execution_engine

    def record_baseline(
        self,
        *,
        project_id: str,
        workspace_root: Path,
        command: str = "python3 -m pytest -q",
        user_approved: bool = False,
    ) -> dict[str, Any]:
        res = self.execution_engine.run_command(
            command=command,
            workspace_root=workspace_root,
            project_id=project_id,
            user_approved=user_approved,
            timeout_seconds=120,
        )
        combined = (res.stdout + "\n" + res.stderr).strip()
        passed, failed = _parse_pytest_counts(combined)
        total = passed + failed
        bid = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO test_baselines (
                    id, project_id, command, passed_count, failed_count, total_count, output_summary
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (bid, project_id, command, passed, failed, total, combined[:4000]),
            )
        return {
            "id": bid,
            "project_id": project_id,
            "command": command,
            "passed_count": passed,
            "failed_count": failed,
            "total_count": total,
            "exit_code": res.exit_code,
        }

    def get_latest_baseline(self, project_id: str) -> dict[str, Any] | None:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM test_baselines WHERE project_id = ? ORDER BY created_at DESC LIMIT 1;",
                (project_id,),
            ).fetchone()
        return dict(row) if row else None

    def check_regressions(
        self,
        *,
        project_id: str,
        workspace_root: Path,
        command: str = "python3 -m pytest -q",
        user_approved: bool = False,
    ) -> dict[str, Any]:
        baseline = self.get_latest_baseline(project_id)
        res = self.execution_engine.run_command(
            command=command,
            workspace_root=workspace_root,
            project_id=project_id,
            user_approved=user_approved,
            timeout_seconds=120,
        )
        combined = (res.stdout + "\n" + res.stderr).strip()
        passed, failed = _parse_pytest_counts(combined)

        regression_detected = False
        reasons: list[str] = []
        if res.exit_code != 0:
            regression_detected = True
            reasons.append(f"Test command exited with code {res.exit_code}.")
        if baseline:
            if failed > int(baseline["failed_count"]):
                regression_detected = True
                reasons.append(
                    f"Failed tests increased from {baseline['failed_count']} to {failed}."
                )
            if passed < int(baseline["passed_count"]):
                regression_detected = True
                reasons.append(
                    f"Passed tests decreased from {baseline['passed_count']} to {passed}."
                )

        return {
            "project_id": project_id,
            "regression_detected": regression_detected,
            "reasons": reasons,
            "baseline": baseline,
            "current": {
                "passed_count": passed,
                "failed_count": failed,
                "exit_code": res.exit_code,
                "duration_ms": res.duration_ms,
            },
        }
