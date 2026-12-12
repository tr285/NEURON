"""Multi-file Patch Engine with unified diff application, conflict detection, and rollback."""

from __future__ import annotations

import difflib
import hashlib
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from backend.core.exceptions import SecurityBoundaryError
from backend.security.boundaries import validate_project_path
from backend.security.secrets import is_sensitive_filename
from database.connection import DatabaseManager


def resolve_workspace_path(workspace_root: Path, rel_path: str) -> Path:
    """Resolve a relative path strictly inside an approved workspace root."""
    root = validate_project_path(workspace_root)
    candidate = (root / rel_path).resolve()
    if not candidate.is_relative_to(root):
        raise SecurityBoundaryError(
            f"Path '{rel_path}' escapes approved workspace.",
            details={"path": rel_path},
        )
    return candidate

HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")

PatchAction = Literal["create", "modify", "rename", "delete"]


class PatchConflictError(RuntimeError):
    """Raised when a patch context does not match target file content."""


@dataclass
class FilePatchOperation:
    """Represents a single file change operation."""

    file_path: str
    action: PatchAction
    new_content: str | None = None
    unified_diff: str | None = None
    new_path: str | None = None
    allow_delete: bool = False


def _sha256(text: str | None) -> str | None:
    if text is None:
        return None
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _detect_line_ending(text: str) -> str:
    if "\r\n" in text:
        return "\r\n"
    return "\n"


def _detect_encoding(path: Path) -> str:
    raw = path.read_bytes()[:4096]
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    try:
        raw.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "latin-1"


def apply_unified_diff_text(original: str, diff_text: str) -> str:
    """Apply a unified diff to original text with strict context validation."""
    line_ending = _detect_line_ending(original)
    orig_lines = original.splitlines()
    diff_lines = diff_text.splitlines()

    # Skip --- / +++ headers if present
    idx = 0
    while idx < len(diff_lines) and (
        diff_lines[idx].startswith("---") or diff_lines[idx].startswith("+++")
    ):
        idx += 1

    result: list[str] = []
    orig_cursor = 0
    hunks_found = 0

    while idx < len(diff_lines):
        line = diff_lines[idx]
        match = HUNK_HEADER_RE.match(line)
        if not match:
            idx += 1
            continue
        hunks_found += 1
        old_start = max(0, int(match.group(1)) - 1)
        if old_start < orig_cursor:
            raise PatchConflictError("Overlapping or out-of-order hunk in unified diff.")
        # Copy unchanged lines before hunk
        result.extend(orig_lines[orig_cursor:old_start])
        orig_cursor = old_start
        idx += 1

        while idx < len(diff_lines) and not diff_lines[idx].startswith("@@ "):
            hline = diff_lines[idx]
            if hline.startswith(" "):
                expected = hline[1:]
                if orig_cursor >= len(orig_lines) or orig_lines[orig_cursor] != expected:
                    actual = orig_lines[orig_cursor] if orig_cursor < len(orig_lines) else "<EOF>"
                    raise PatchConflictError(
                        f"Context mismatch at line {orig_cursor + 1}: expected '{expected}', got '{actual}'."
                    )
                result.append(orig_lines[orig_cursor])
                orig_cursor += 1
            elif hline.startswith("-"):
                expected = hline[1:]
                if orig_cursor >= len(orig_lines) or orig_lines[orig_cursor] != expected:
                    actual = orig_lines[orig_cursor] if orig_cursor < len(orig_lines) else "<EOF>"
                    raise PatchConflictError(
                        f"Deletion mismatch at line {orig_cursor + 1}: expected '{expected}', got '{actual}'."
                    )
                orig_cursor += 1
            elif hline.startswith("+"):
                result.append(hline[1:])
            elif hline.startswith("\\"):
                pass  # "\ No newline at end of file"
            idx += 1

    if hunks_found == 0:
        raise PatchConflictError("No valid @@ hunk headers found in unified diff.")

    result.extend(orig_lines[orig_cursor:])
    joined = line_ending.join(result)
    if original.endswith(("\n", "\r\n")) and not joined.endswith(("\n", "\r\n")):
        joined += line_ending
    return joined


def generate_unified_diff(file_path: str, before: str, after: str) -> str:
    """Generate a standard unified diff string."""
    diff = difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile=f"a/{file_path}",
        tofile=f"b/{file_path}",
    )
    return "".join(diff)


class FilePatchEngine:
    """Applies, tracks, previews, and rolls back multi-file workspace patches."""

    def __init__(self, db_manager: DatabaseManager | None = None) -> None:
        self.db_manager = db_manager

    def _validate_target(self, workspace_root: Path, rel_path: str) -> Path:
        resolved = resolve_workspace_path(workspace_root, rel_path)
        if is_sensitive_filename(resolved):
            raise SecurityBoundaryError(
                f"Refusing to modify sensitive file '{rel_path}'."
            )
        return resolved

    def preview_operation(
        self, workspace_root: Path, op: FilePatchOperation
    ) -> dict[str, Any]:
        """Validate patch applicability and return before/after diff without writing."""
        target = self._validate_target(workspace_root, op.file_path)
        if op.action == "create":
            if target.exists():
                raise PatchConflictError(f"Cannot create '{op.file_path}': file already exists.")
            after = op.new_content or ""
            return {
                "file_path": op.file_path,
                "action": "create",
                "before": "",
                "after": after,
                "unified_diff": generate_unified_diff(op.file_path, "", after),
            }

        if not target.exists():
            raise PatchConflictError(f"Target file '{op.file_path}' does not exist.")
        enc = _detect_encoding(target)
        before = target.read_text(encoding=enc)

        if op.action == "delete":
            if not op.allow_delete:
                raise SecurityBoundaryError(
                    f"Deleting '{op.file_path}' requires explicit approval."
                )
            return {
                "file_path": op.file_path,
                "action": "delete",
                "before": before,
                "after": "",
                "unified_diff": generate_unified_diff(op.file_path, before, ""),
            }

        if op.action == "rename":
            if not op.new_path:
                raise ValueError("new_path is required for rename action.")
            new_target = self._validate_target(workspace_root, op.new_path)
            if new_target.exists():
                raise PatchConflictError(f"Rename destination '{op.new_path}' already exists.")
            return {
                "file_path": op.file_path,
                "new_path": op.new_path,
                "action": "rename",
                "before": before,
                "after": before,
                "unified_diff": f"rename from {op.file_path}\nrename to {op.new_path}\n",
            }

        # modify
        if op.unified_diff:
            after = apply_unified_diff_text(before, op.unified_diff)
        elif op.new_content is not None:
            le = _detect_line_ending(before)
            after = op.new_content.replace("\r\n", "\n").replace("\n", le)
        else:
            raise ValueError("Either unified_diff or new_content is required for modify.")

        return {
            "file_path": op.file_path,
            "action": "modify",
            "before": before,
            "after": after,
            "unified_diff": generate_unified_diff(op.file_path, before, after),
            "encoding": enc,
        }

    def apply_patches(
        self,
        *,
        task_id: str,
        workspace_root: Path,
        operations: list[FilePatchOperation],
    ) -> list[dict[str, Any]]:
        """Validate all operations first, then apply atomically and record in SQLite."""
        previews: list[tuple[FilePatchOperation, dict[str, Any]]] = []
        for op in operations:
            previews.append((op, self.preview_operation(workspace_root, op)))

        records: list[dict[str, Any]] = []
        for op, prev in previews:
            target = self._validate_target(workspace_root, op.file_path)
            if op.action == "create":
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(prev["after"], encoding="utf-8")
            elif op.action == "modify":
                enc = prev.get("encoding", "utf-8")
                target.write_text(prev["after"], encoding=enc)
            elif op.action == "rename":
                new_target = self._validate_target(workspace_root, str(op.new_path))
                new_target.parent.mkdir(parents=True, exist_ok=True)
                target.rename(new_target)
            elif op.action == "delete":
                target.unlink()

            patch_id = str(uuid.uuid4())
            if self.db_manager:
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        """
                        INSERT INTO coding_task_patches (
                            id, task_id, file_path, action, new_path, unified_diff,
                            before_content, after_content, before_hash, after_hash, applied, rolled_back
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0);
                        """,
                        (
                            patch_id,
                            task_id,
                            op.file_path,
                            op.action,
                            op.new_path,
                            prev["unified_diff"],
                            prev["before"],
                            prev["after"],
                            _sha256(prev["before"]),
                            _sha256(prev["after"]),
                        ),
                    )
            records.append(
                {
                    "id": patch_id,
                    "file_path": op.file_path,
                    "action": op.action,
                    "new_path": op.new_path,
                    "unified_diff": prev["unified_diff"],
                    "applied": True,
                }
            )
        return records

    def rollback_task_patches(self, task_id: str, workspace_root: Path) -> list[str]:
        """Roll back all applied patches for a task in reverse order."""
        if not self.db_manager:
            return []
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM coding_task_patches
                WHERE task_id = ? AND applied = 1 AND rolled_back = 0
                ORDER BY rowid DESC;
                """,
                (task_id,),
            ).fetchall()

        reverted: list[str] = []
        for row in rows:
            action = row["action"]
            rel = row["file_path"]
            target = self._validate_target(workspace_root, rel)
            if action == "create":
                if target.exists():
                    target.unlink()
            elif action in ("modify", "delete"):
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(row["before_content"] or "", encoding="utf-8")
            elif action == "rename" and row["new_path"]:
                dest = self._validate_target(workspace_root, row["new_path"])
                if dest.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    dest.rename(target)

            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE coding_task_patches SET rolled_back = 1 WHERE id = ?;",
                    (row["id"],),
                )
            reverted.append(rel)
        return reverted

    def list_task_patches(self, task_id: str) -> list[dict[str, Any]]:
        if not self.db_manager:
            return []
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM coding_task_patches WHERE task_id = ? ORDER BY rowid ASC;",
                (task_id,),
            ).fetchall()
        return [dict(r) for r in rows]
