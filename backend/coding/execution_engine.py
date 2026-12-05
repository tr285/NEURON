"""Policy-validated Command Execution Engine for NEURON Autonomous Coding."""

from __future__ import annotations

import re
import shlex
import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.core.exceptions import SecurityBoundaryError
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from backend.security.boundaries import validate_project_path
from backend.security.secrets import SECRET_PATTERNS
from database.connection import DatabaseManager

ALLOWED_BINARIES: frozenset[str] = frozenset(
    {
        "python",
        "python3",
        "pytest",
        "pip",
        "npm",
        "npx",
        "node",
        "tsc",
        "ruff",
        "flake8",
        "mypy",
        "black",
        "eslint",
        "cargo",
        "git",
        "java",
        "javac",
        "mvn",
        "gradle",
    }
)

BLOCKED_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\brm\s+-rf\b", re.IGNORECASE),
    re.compile(r"\bsudo\b", re.IGNORECASE),
    re.compile(r"\b(?:curl|wget)\b", re.IGNORECASE),
    re.compile(r"\b(?:mkfs|dd|shutdown|reboot|chmod\s+777)\b", re.IGNORECASE),
    re.compile(r"git\s+push\s+.*--force", re.IGNORECASE),
    re.compile(r"git\s+reset\s+--hard", re.IGNORECASE),
    re.compile(r"[;&|`$<>]"),
)


@dataclass(frozen=True)
class CommandResult:
    """Result of a policy-checked command execution."""

    command: str
    allowed: bool
    exit_code: int | None
    stdout: str
    stderr: str
    duration_ms: float
    policy_reason: str


def redact_secrets(text: str) -> str:
    """Redact known secret patterns before storing or returning command output."""
    redacted = text
    for label, pat in SECRET_PATTERNS:
        redacted = pat.sub(f"[REDACTED:{label}]", redacted)
    return redacted


class ExecutionEngine:
    """Executes approved dev/test/build commands inside an approved workspace."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        permission_manager: AutonomousPermissionManager | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.permission_manager = permission_manager

    def validate_command(self, command: str) -> tuple[bool, str, list[str]]:
        """Validate command against security policy without executing it."""
        stripped = command.strip()
        if not stripped:
            return False, "Empty command is not allowed.", []

        for pat in BLOCKED_PATTERNS:
            if pat.search(stripped):
                return False, f"Blocked dangerous command pattern: {pat.pattern}", []

        try:
            parts = shlex.split(stripped)
        except ValueError as exc:
            return False, f"Invalid command syntax: {exc}", []

        if not parts:
            return False, "Empty parsed command.", []

        exe = Path(parts[0]).name
        if exe not in ALLOWED_BINARIES:
            return False, f"Executable '{exe}' is not in the approved developer allowlist.", []

        return True, "Approved developer command.", parts

    def run_command(
        self,
        *,
        command: str,
        workspace_root: Path,
        task_id: str | None = None,
        project_id: str | None = None,
        timeout_seconds: int = 60,
        user_approved: bool = False,
        max_output_chars: int = 16000,
    ) -> CommandResult:
        resolved_cwd = validate_project_path(workspace_root)
        allowed, reason, parts = self.validate_command(command)

        if not allowed:
            self._record_history(
                task_id=task_id,
                project_id=project_id,
                command=command,
                working_dir=str(resolved_cwd),
                allowed=False,
                policy_reason=reason,
                exit_code=None,
                stdout="",
                stderr=reason,
                duration_ms=0.0,
            )
            raise SecurityBoundaryError(reason, details={"command": command})

        if self.permission_manager is not None:
            self.permission_manager.check_and_audit(
                action_name="run_project_tests" if "pytest" in command or "test" in command else "execute_script",
                level=PermissionLevel.LEVEL_3_APPROVAL_REQUIRED,
                project_id=project_id,
                user_approved=user_approved,
                actor="execution_engine",
                details={"command": command},
            )

        started = time.perf_counter()
        try:
            import os
            import sys

            exec_parts = list(parts)
            if exec_parts and exec_parts[0] in ("python", "python3"):
                exec_parts[0] = sys.executable
            env = os.environ.copy()
            venv_bin = str(Path(sys.executable).parent)
            env["PATH"] = f"{venv_bin}{os.pathsep}{env.get('PATH', '')}"
            proc = subprocess.run(
                exec_parts,
                cwd=str(resolved_cwd),
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=env,
                shell=False,
            )
            duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
            stdout = redact_secrets(proc.stdout)[:max_output_chars]
            stderr = redact_secrets(proc.stderr)[:max_output_chars]
            exit_code = proc.returncode
        except subprocess.TimeoutExpired:
            duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
            stdout = ""
            stderr = f"Command timed out after {timeout_seconds}s."
            exit_code = -1

        self._record_history(
            task_id=task_id,
            project_id=project_id,
            command=command,
            working_dir=str(resolved_cwd),
            allowed=True,
            policy_reason=reason,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            duration_ms=duration_ms,
        )
        return CommandResult(
            command=command,
            allowed=True,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            duration_ms=duration_ms,
            policy_reason=reason,
        )

    def _record_history(
        self,
        *,
        task_id: str | None,
        project_id: str | None,
        command: str,
        working_dir: str,
        allowed: bool,
        policy_reason: str,
        exit_code: int | None,
        stdout: str,
        stderr: str,
        duration_ms: float,
    ) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO coding_command_history (
                    id, task_id, project_id, command, working_dir, allowed,
                    policy_reason, exit_code, stdout, stderr, duration_ms
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    task_id,
                    project_id,
                    command,
                    working_dir,
                    1 if allowed else 0,
                    policy_reason,
                    exit_code,
                    stdout,
                    stderr,
                    duration_ms,
                ),
            )

    def list_history(self, task_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if task_id:
                rows = conn.execute(
                    "SELECT * FROM coding_command_history WHERE task_id = ? ORDER BY created_at DESC LIMIT ?;",
                    (task_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM coding_command_history ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        return [dict(r) for r in rows]
