"""Verification Gate for NEURON TITAN X employee tasks.

Enforces: an employee must NOT report a task as completed unless verified.
"""
from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class GateVerdict(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    BLOCKED = "blocked"


@dataclass
class VerificationResult:
    check_name: str
    verdict: GateVerdict
    evidence: dict[str, Any] = field(default_factory=dict)
    message: str = ""
    latency_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "check_name": self.check_name,
            "verdict": self.verdict.value,
            "evidence": self.evidence,
            "message": self.message,
            "latency_ms": self.latency_ms,
        }


@dataclass
class VerificationGateResult:
    task_id: str
    employee_id: str
    overall_verdict: GateVerdict
    checks: list[VerificationResult] = field(default_factory=list)
    acceptance_criteria_met: bool = False
    total_latency_ms: float = 0.0
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "employee_id": self.employee_id,
            "overall_verdict": self.overall_verdict.value,
            "checks": [c.to_dict() for c in self.checks],
            "acceptance_criteria_met": self.acceptance_criteria_met,
            "total_latency_ms": self.total_latency_ms,
            "created_at": self.created_at,
        }

    @property
    def passed(self) -> bool:
        return self.overall_verdict == GateVerdict.PASS and self.acceptance_criteria_met


class VerificationGate:
    """Verifies employee deliverables before they can be marked complete."""

    def __init__(self) -> None:
        self._results: dict[str, VerificationGateResult] = {}

    def verify(
        self,
        *,
        task_id: str,
        employee_id: str,
        deliverable: str,
        acceptance_criteria: list[str] | None = None,
        files_to_check: list[str] | None = None,
        commands_to_run: list[str] | None = None,
        repo_root: str | None = None,
    ) -> VerificationGateResult:
        started = time.perf_counter()
        checks: list[VerificationResult] = []

        checks.append(self._check_deliverable_present(deliverable))
        criteria_met = self._check_acceptance_criteria(deliverable, acceptance_criteria or [])
        checks.append(criteria_met)

        if files_to_check:
            for fpath in files_to_check:
                checks.append(self._check_file_exists(fpath))

        if commands_to_run and repo_root:
            for cmd in commands_to_run:
                checks.append(self._run_command(cmd, repo_root))

        failed = [c for c in checks if c.verdict == GateVerdict.FAIL]
        blocked = [c for c in checks if c.verdict == GateVerdict.BLOCKED]
        if blocked:
            overall = GateVerdict.BLOCKED
        elif failed:
            overall = GateVerdict.FAIL
        else:
            overall = GateVerdict.PASS

        result = VerificationGateResult(
            task_id=task_id,
            employee_id=employee_id,
            overall_verdict=overall,
            checks=checks,
            acceptance_criteria_met=criteria_met.verdict == GateVerdict.PASS,
            total_latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
        )
        self._results[task_id] = result
        return result

    def get_result(self, task_id: str) -> VerificationGateResult | None:
        return self._results.get(task_id)

    def list_results(self) -> list[VerificationGateResult]:
        return list(self._results.values())

    def _check_deliverable_present(self, deliverable: str) -> VerificationResult:
        started = time.perf_counter()
        if deliverable and deliverable.strip() and len(deliverable.strip()) >= 10:
            return VerificationResult(
                check_name="deliverable_present",
                verdict=GateVerdict.PASS,
                evidence={"length": len(deliverable)},
                message="Deliverable is present and substantive.",
                latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
            )
        return VerificationResult(
            check_name="deliverable_present",
            verdict=GateVerdict.FAIL,
            evidence={"length": len(deliverable or "")},
            message="Deliverable is missing or too short (< 10 chars).",
            latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
        )

    def _check_acceptance_criteria(
        self, deliverable: str, criteria: list[str]
    ) -> VerificationResult:
        started = time.perf_counter()
        if not criteria:
            return VerificationResult(
                check_name="acceptance_criteria",
                verdict=GateVerdict.PASS,
                evidence={"criteria_count": 0},
                message="No acceptance criteria specified.",
                latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
            )
        lower = deliverable.lower()
        missing = [c for c in criteria if c.lower() not in lower]
        if not missing:
            return VerificationResult(
                check_name="acceptance_criteria",
                verdict=GateVerdict.PASS,
                evidence={"criteria_count": len(criteria), "missing": []},
                message="All acceptance criteria addressed.",
                latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
            )
        return VerificationResult(
            check_name="acceptance_criteria",
            verdict=GateVerdict.FAIL,
            evidence={"criteria_count": len(criteria), "missing": missing},
            message=f"Missing criteria: {', '.join(missing)}.",
            latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
        )

    def _check_file_exists(self, file_path: str) -> VerificationResult:
        started = time.perf_counter()
        p = Path(file_path)
        if p.exists():
            return VerificationResult(
                check_name=f"file_exists:{p.name}",
                verdict=GateVerdict.PASS,
                evidence={"path": str(p), "exists": True},
                message=f"File {p.name} exists.",
                latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
            )
        return VerificationResult(
            check_name=f"file_exists:{p.name}",
            verdict=GateVerdict.FAIL,
            evidence={"path": str(p), "exists": False},
            message=f"File {p.name} does not exist.",
            latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
        )

    def _run_command(self, command: str, repo_root: str) -> VerificationResult:
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                command,
                shell=True,
                cwd=repo_root,
                capture_output=True,
                text=True,
                timeout=60,
            )
            latency = round((time.perf_counter() - started) * 1000.0, 1)
            if proc.returncode == 0:
                return VerificationResult(
                    check_name=f"command:{command[:40]}",
                    verdict=GateVerdict.PASS,
                    evidence={"returncode": 0, "stdout": proc.stdout[:500]},
                    message=f"Command succeeded: {command}",
                    latency_ms=latency,
                )
            return VerificationResult(
                check_name=f"command:{command[:40]}",
                verdict=GateVerdict.FAIL,
                evidence={"returncode": proc.returncode, "stderr": proc.stderr[:500]},
                message=f"Command failed (exit {proc.returncode}): {command}",
                latency_ms=latency,
            )
        except subprocess.TimeoutExpired:
            return VerificationResult(
                check_name=f"command:{command[:40]}",
                verdict=GateVerdict.BLOCKED,
                evidence={"timeout": True},
                message=f"Command timed out: {command}",
                latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
            )
        except Exception as exc:
            return VerificationResult(
                check_name=f"command:{command[:40]}",
                verdict=GateVerdict.BLOCKED,
                evidence={"error": str(exc)},
                message=f"Command error: {exc}",
                latency_ms=round((time.perf_counter() - started) * 1000.0, 1),
            )

