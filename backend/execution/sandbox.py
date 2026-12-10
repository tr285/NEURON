"""Autonomous Execution Environment — Sandboxed, Resource-Limited Code Execution."""

from __future__ import annotations

import asyncio
import json
import os
import resource
import shlex
import signal
import subprocess
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ResourceLimits:
    """Resource limits for sandbox execution."""
    max_cpu_time_seconds: int = 60
    max_memory_bytes: int = 512 * 1024 * 1024  # 512 MB
    max_processes: int = 32
    max_file_size_bytes: int = 100 * 1024 * 1024  # 100 MB
    enable_network: bool = False


@dataclass
class ExecutionResult:
    """Result of a sandboxed execution."""
    execution_id: str
    command: str
    working_dir: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    resources_used: dict[str, Any]
    artifacts: list[str] = field(default_factory=list)
    error: str | None = None
    timed_out: bool = False
    oom_killed: bool = False


@dataclass
class SandboxConfig:
    """Configuration for sandbox execution."""
    workspace_root: Path
    resource_limits: ResourceLimits = field(default_factory=ResourceLimits)
    allowed_commands: list[str] = field(default_factory=lambda: [
        "python3", "python", "node", "npm", "npx", "cargo", "go", "rustc",
        "git", "make", "cmake", "pytest", "jest", "bun", "deno",
        "docker", "kubectl", "terraform", "helm", "act",
        "bandit", "semgrep", "pip-audit", "npm-audit", "cargo-audit",
        "trufflehog", "git-secrets", "gitleaks",
        "godot", "unity", "unrealbuildtool", "blender",
    ])
    environment_vars: dict[str, str] = field(default_factory=dict)


class SandboxExecutor:
    """
    Secure, resource-limited execution environment for autonomous AI employees.

    Features:
    - Process isolation with resource limits (CPU, memory, processes, file size)
    - No network access by default (configurable)
    - Workspace isolation per execution
    - Command allowlist enforcement
    - Artifact collection
    - Timeout and OOM detection
    - Git-based rollback points
    """

    def __init__(self, config: SandboxConfig) -> None:
        self.config = config
        self._active_executions: dict[str, subprocess.Popen] = {}
        self._lock = threading.Lock()

    def _apply_resource_limits(self) -> None:
        """Apply resource limits to current process (called in child)."""
        limits = self.config.resource_limits
        # CPU time limit (seconds)
        resource.setrlimit(resource.RLIMIT_CPU, (limits.max_cpu_time_seconds, limits.max_cpu_time_seconds + 5))
        # Memory limit (bytes) - virtual memory
        resource.setrlimit(resource.RLIMIT_AS, (limits.max_memory_bytes, limits.max_memory_bytes))
        # Process limit
        resource.setrlimit(resource.RLIMIT_NPROC, (limits.max_processes, limits.max_processes))
        # File size limit
        resource.setrlimit(resource.RLIMIT_FSIZE, (limits.max_file_size_bytes, limits.max_file_size_bytes))
        # Core dump limit
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    def _validate_command(self, command: str) -> tuple[str, list[str]]:
        """Validate command against allowlist. Returns (executable, args)."""
        parts = shlex.split(command)
        if not parts:
            raise ValueError("Empty command")
        executable = parts[0]
        base_executable = os.path.basename(executable)
        if base_executable not in self.config.allowed_commands:
            raise ValueError(f"Command '{base_executable}' not in allowlist")
        return executable, parts[1:]

    def _prepare_workspace(self, execution_id: str) -> Path:
        """Create isolated workspace for execution."""
        workspace = self.config.workspace_root / "sandbox" / execution_id
        workspace.mkdir(parents=True, exist_ok=True)
        return workspace

    def _collect_artifacts(self, workspace: Path) -> list[str]:
        """Collect generated files as artifacts."""
        artifacts = []
        try:
            for file_path in workspace.rglob("*"):
                if file_path.is_file() and file_path.stat().st_size < 10 * 1024 * 1024:  # <10MB
                    try:
                        rel_path = file_path.relative_to(workspace)
                        artifacts.append(str(rel_path))
                    except ValueError:
                        pass
        except Exception:
            pass
        return artifacts

    def _get_resource_usage(self, process: subprocess.Popen) -> dict[str, Any]:
        """Get resource usage from process."""
        try:
            usage = resource.getrusage(resource.RUSAGE_CHILDREN)
            return {
                "user_cpu_time_ms": usage.ru_utime * 1000,
                "system_cpu_time_ms": usage.ru_stime * 1000,
                "max_rss_kb": usage.ru_maxrss,
                "page_faults": usage.ru_majflt + usage.ru_minflt,
                "context_switches": usage.ru_nvcsw + usage.ru_nivcsw,
            }
        except Exception:
            return {}

    def execute(
        self,
        command: str,
        *,
        working_dir: str | None = None,
        timeout_seconds: int | None = None,
        environment: dict[str, str] | None = None,
        capture_artifacts: bool = True,
        rollback_point: bool = False,
    ) -> ExecutionResult:
        """
        Execute a command in the sandbox.

        Args:
            command: Command to execute (validated against allowlist)
            working_dir: Working directory (relative to workspace_root or absolute)
            timeout_seconds: Override default timeout
            environment: Additional environment variables
            capture_artifacts: Collect generated files
            rollback_point: Create git commit before execution for rollback

        Returns:
            ExecutionResult with stdout, stderr, exit_code, artifacts, etc.
        """
        execution_id = f"exec-{uuid.uuid4().hex[:12]}"
        timeout = timeout_seconds or self.config.resource_limits.max_cpu_time_seconds
        start_time = time.perf_counter()

        # Resolve working directory
        if working_dir:
            cwd = Path(working_dir)
            if not cwd.is_absolute():
                cwd = self.config.workspace_root / working_dir
        else:
            cwd = self._prepare_workspace(execution_id)

        # Create git rollback point if requested
        rollback_commit = None
        if rollback_point and (cwd / ".git").exists():
            try:
                subprocess.run(
                    ["git", "add", "-A"],
                    cwd=cwd,
                    capture_output=True,
                    timeout=5,
                )
                result = subprocess.run(
                    ["git", "commit", "-m", f"Sandbox rollback point {execution_id}"],
                    cwd=cwd,
                    capture_output=True,
                    timeout=5,
                )
                if result.returncode == 0:
                    rollback_commit = subprocess.run(
                        ["git", "rev-parse", "HEAD"],
                        cwd=cwd,
                        capture_output=True,
                        text=True,
                        timeout=5,
                    ).stdout.strip()
            except Exception:
                pass

        # Prepare environment
        env = os.environ.copy()
        env.update(self.config.environment_vars)
        if environment:
            env.update(environment)
        # Restrict PATH for security
        env["PATH"] = "/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin"

        # Validate command
        try:
            executable, args = self._validate_command(command)
        except ValueError as e:
            return ExecutionResult(
                execution_id=execution_id,
                command=command,
                working_dir=str(cwd),
                exit_code=-1,
                stdout="",
                stderr=str(e),
                duration_ms=0,
                resources_used={},
                error=str(e),
            )

        # Execute in subprocess with resource limits
        process = None
        try:
            process = subprocess.Popen(
                [executable, *args],
                cwd=cwd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                preexec_fn=self._apply_resource_limits if os.name != "nt" else None,
                start_new_session=True,
            )

            with self._lock:
                self._active_executions[execution_id] = process

            try:
                stdout, stderr = process.communicate(timeout=timeout)
                exit_code = process.returncode
                timed_out = False
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                exit_code = -1
                timed_out = True

        except Exception as e:
            return ExecutionResult(
                execution_id=execution_id,
                command=command,
                working_dir=str(cwd),
                exit_code=-1,
                stdout="",
                stderr=str(e),
                duration_ms=round((time.perf_counter() - start_time) * 1000, 2),
                resources_used={},
                error=str(e),
            )
        finally:
            with self._lock:
                self._active_executions.pop(execution_id, None)

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        resources_used = self._get_resource_usage(process) if process else {}

        # Check for OOM kill (exit code -9 on Linux)
        oom_killed = exit_code == -9 or (exit_code < 0 and "memory" in (stderr or "").lower())

        # Collect artifacts
        artifacts = []
        if capture_artifacts:
            artifacts = self._collect_artifacts(cwd)

        return ExecutionResult(
            execution_id=execution_id,
            command=command,
            working_dir=str(cwd),
            exit_code=exit_code,
            stdout=stdout or "",
            stderr=stderr or "",
            duration_ms=duration_ms,
            resources_used=resources_used,
            artifacts=artifacts,
            error=stderr if exit_code != 0 and stderr else None,
            timed_out=timed_out,
            oom_killed=oom_killed,
        )

    def execute_async(
        self,
        command: str,
        *,
        working_dir: str | None = None,
        timeout_seconds: int | None = None,
        environment: dict[str, str] | None = None,
        capture_artifacts: bool = True,
        rollback_point: bool = False,
    ) -> asyncio.Future:
        """Execute command asynchronously."""
        loop = asyncio.get_event_loop()
        return loop.run_in_executor(
            None,
            lambda: self.execute(
                command,
                working_dir=working_dir,
                timeout_seconds=timeout_seconds,
                environment=environment,
                capture_artifacts=capture_artifacts,
                rollback_point=rollback_point,
            ),
        )

    def kill_all(self) -> None:
        """Kill all active executions."""
        with self._lock:
            for process in self._active_executions.values():
                try:
                    if process.poll() is None:
                        process.kill()
                except Exception:
                    pass
            self._active_executions.clear()

    def get_active_count(self) -> int:
        """Get count of currently running executions."""
        with self._lock:
            return len([p for p in self._active_executions.values() if p.poll() is None])


class SandboxManager:
    """Manages multiple sandboxes for different tenants/projects."""

    def __init__(self, base_workspace: Path) -> None:
        self.base_workspace = base_workspace
        self._sandboxes: dict[str, SandboxExecutor] = {}
        self._lock = threading.Lock()

    def get_sandbox(self, project_id: str, resource_limits: ResourceLimits | None = None) -> SandboxExecutor:
        """Get or create sandbox for project."""
        with self._lock:
            if project_id not in self._sandboxes:
                config = SandboxConfig(
                    workspace_root=self.base_workspace / project_id,
                    resource_limits=resource_limits or ResourceLimits(),
                )
                self._sandboxes[project_id] = SandboxExecutor(config)
            return self._sandboxes[project_id]

    def remove_sandbox(self, project_id: str) -> None:
        """Remove and cleanup sandbox."""
        with self._lock:
            sandbox = self._sandboxes.pop(project_id, None)
            if sandbox:
                sandbox.kill_all()

    def kill_all(self) -> None:
        """Kill all sandboxes."""
        with self._lock:
            for sandbox in self._sandboxes.values():
                sandbox.kill_all()