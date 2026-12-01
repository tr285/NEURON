"""Autonomous Debugging Engine with stack-trace analysis and bounded retries."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backend.coding.patch_engine import FilePatchEngine, FilePatchOperation
from backend.coding.verification_engine import VerificationEngine, VerificationReport
from backend.cognitive.router import ModelRouter

PY_TRACE_RE = re.compile(r'File "([^"]+)", line (\d+)')
JS_TRACE_RE = re.compile(r"\(([^():]+):(\d+):(\d+)\)")


@dataclass
class DebugAttempt:
    """Record of a single autonomous debugging attempt."""

    attempt: int
    error_signature: str
    root_cause_files: list[str]
    patches_applied: list[str]
    resolved: bool
    notes: str = ""


@dataclass
class DebugResult:
    """Final outcome of bounded autonomous debugging."""

    resolved: bool
    attempts: list[DebugAttempt] = field(default_factory=list)
    final_verification: VerificationReport | None = None
    reason: str = ""


def extract_trace_locations(error_text: str, workspace_root: Path) -> list[str]:
    """Extract workspace-relative file paths from Python/JS stack traces."""
    found: list[str] = []
    root_str = str(workspace_root.resolve())
    for match in PY_TRACE_RE.finditer(error_text):
        raw_path = match.group(1)
        rel = raw_path.replace(root_str + "/", "") if raw_path.startswith(root_str) else raw_path
        if rel not in found and not rel.startswith("/"):
            found.append(rel)
    for match in JS_TRACE_RE.finditer(error_text):
        raw_path = match.group(1)
        rel = raw_path.replace(root_str + "/", "") if raw_path.startswith(root_str) else raw_path
        if rel not in found and not rel.startswith("/"):
            found.append(rel)
    return found


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract a JSON object from model output, tolerating markdown fences or surrounding prose."""
    text = raw_text.strip()
    if "```json" in text:
        text = text.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in text:
        text = text.split("```", 1)[1].split("```", 1)[0].strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("No valid JSON object found in model output.")


def parse_json_patches(raw_text: str) -> list[FilePatchOperation]:
    """Extract structured patch operations from model JSON output."""
    data = extract_json_object(raw_text)
    items = data.get("patches", data) if isinstance(data, dict) else data
    ops: list[FilePatchOperation] = []
    if not isinstance(items, list):
        return ops
    for item in items:
        if not isinstance(item, dict) or "file_path" not in item:
            continue
        ops.append(
            FilePatchOperation(
                file_path=str(item["file_path"]),
                action=str(item.get("action", "modify")),  # type: ignore[arg-type]
                new_content=item.get("new_content"),
                unified_diff=item.get("unified_diff"),
                new_path=item.get("new_path"),
                allow_delete=bool(item.get("allow_delete", False)),
            )
        )
    return ops


class AutonomousDebuggingEngine:
    """Diagnoses verification failures and applies bounded fixes via ECHO instructions."""

    def __init__(
        self,
        model_router: ModelRouter,
        patch_engine: FilePatchEngine,
        verification_engine: VerificationEngine,
    ) -> None:
        self.model_router = model_router
        self.patch_engine = patch_engine
        self.verification_engine = verification_engine

    async def debug_and_fix(
        self,
        *,
        task_id: str,
        project_id: str,
        workspace_root: Path,
        initial_report: VerificationReport,
        modified_files: list[str],
        test_command: str | None = None,
        user_approved: bool = False,
        max_retries: int = 2,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
    ) -> DebugResult:
        if initial_report.verified:
            return DebugResult(
                resolved=True,
                final_verification=initial_report,
                reason="Verification already passed.",
            )

        seen_signatures: set[str] = set()
        attempts: list[DebugAttempt] = []
        current_report = initial_report

        for attempt_num in range(1, max_retries + 1):
            failure_text = "\n".join(
                f"- {c.name}: {c.details}" for c in current_report.failed
            ) + "\n" + current_report.test_output
            sig = hashlib.sha256(failure_text.strip().encode("utf-8")).hexdigest()[:16]

            if sig in seen_signatures:
                return DebugResult(
                    resolved=False,
                    attempts=attempts,
                    final_verification=current_report,
                    reason="Recurring identical failure detected; stopping bounded retries.",
                )
            seen_signatures.add(sig)

            trace_files = extract_trace_locations(failure_text, workspace_root)
            target_files = list(dict.fromkeys([*trace_files, *modified_files]))[:6]

            file_snippets: list[str] = []
            for rel in target_files:
                fpath = (workspace_root / rel).resolve()
                if fpath.is_file():
                    content = fpath.read_text(encoding="utf-8", errors="replace")[:4000]
                    file_snippets.append(f"### {rel}\n```\n{content}\n```")

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are ECHO, NEURON's autonomous debugging specialist. "
                        "Analyze the failure and respond ONLY with JSON containing a 'patches' array: "
                        '{"patches": [{"file_path": "...", "action": "modify", "new_content": "..."}]}.'
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Failures:\n{failure_text[:3000]}\n\n"
                        f"Relevant files:\n" + "\n\n".join(file_snippets)
                    ),
                },
            ]

            try:
                resp = await self.model_router.route_and_generate(
                    messages=messages,
                    complexity="complex",
                    preferred_provider=preferred_provider,
                    preferred_model=preferred_model,
                    max_tokens=8192,
                )
                ops = parse_json_patches(resp.text)
            except Exception as exc:
                attempts.append(
                    DebugAttempt(
                        attempt=attempt_num,
                        error_signature=sig,
                        root_cause_files=target_files,
                        patches_applied=[],
                        resolved=False,
                        notes=f"Fix generation failed: {exc}",
                    )
                )
                return DebugResult(
                    resolved=False,
                    attempts=attempts,
                    final_verification=current_report,
                    reason=f"Unresolved: {exc}",
                )

            if not ops:
                attempts.append(
                    DebugAttempt(
                        attempt=attempt_num,
                        error_signature=sig,
                        root_cause_files=target_files,
                        patches_applied=[],
                        resolved=False,
                        notes="Model produced no structured patches.",
                    )
                )
                return DebugResult(
                    resolved=False,
                    attempts=attempts,
                    final_verification=current_report,
                    reason="Unresolved: model produced no applicable patches.",
                )

            applied = self.patch_engine.apply_patches(
                task_id=task_id,
                workspace_root=workspace_root,
                operations=ops,
            )
            patched_paths = [p["file_path"] for p in applied]
            all_modified = list(dict.fromkeys([*modified_files, *patched_paths]))

            current_report = self.verification_engine.verify_workspace(
                workspace_root=workspace_root,
                modified_files=all_modified,
                task_id=task_id,
                project_id=project_id,
                test_command=test_command,
                user_approved=user_approved,
            )
            is_resolved = len(current_report.failed) == 0
            attempts.append(
                DebugAttempt(
                    attempt=attempt_num,
                    error_signature=sig,
                    root_cause_files=target_files,
                    patches_applied=patched_paths,
                    resolved=is_resolved,
                    notes="All checks/tests passed" if is_resolved else "Still failing",
                )
            )
            if is_resolved:
                return DebugResult(
                    resolved=True,
                    attempts=attempts,
                    final_verification=current_report,
                    reason=f"Resolved on debug attempt {attempt_num}.",
                )

        return DebugResult(
            resolved=False,
            attempts=attempts,
            final_verification=current_report,
            reason=f"Unresolved after {max_retries} bounded debug attempts.",
        )
