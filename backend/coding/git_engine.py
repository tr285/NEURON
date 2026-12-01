"""Git Management Engine for safe branching, checkpoints, and rollback."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GitState:
    """Current Git repository state."""

    is_git_repo: bool
    branch: str | None
    has_uncommitted_changes: bool
    changed_files: list[str]
    head_sha: str | None


class GitManagementEngine:
    """Manages NEURON branches, checkpoints, diffs, and safe rollbacks."""

    def _run_git(self, repo_root: Path, args: list[str], timeout: int = 10) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def get_state(self, repo_root: Path) -> GitState:
        if not (repo_root / ".git").exists():
            check = self._run_git(repo_root, ["rev-parse", "--is-inside-work-tree"])
            if check.returncode != 0:
                return GitState(
                    is_git_repo=False,
                    branch=None,
                    has_uncommitted_changes=False,
                    changed_files=[],
                    head_sha=None,
                )

        branch_proc = self._run_git(repo_root, ["rev-parse", "--abbrev-ref", "HEAD"])
        branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 else None

        sha_proc = self._run_git(repo_root, ["rev-parse", "HEAD"])
        head_sha = sha_proc.stdout.strip() if sha_proc.returncode == 0 else None

        status_proc = self._run_git(repo_root, ["status", "--porcelain"])
        changed = [
            line[3:].strip()
            for line in status_proc.stdout.splitlines()
            if line.strip()
        ]
        return GitState(
            is_git_repo=True,
            branch=branch,
            has_uncommitted_changes=bool(changed),
            changed_files=changed,
            head_sha=head_sha,
        )

    def create_neuron_branch(self, repo_root: Path, task_id: str) -> dict[str, Any]:
        state = self.get_state(repo_root)
        if not state.is_git_repo:
            return {"created": False, "reason": "Not a git repository."}
        branch_name = f"neuron/{task_id[:12]}"
        if state.branch == branch_name:
            return {"created": True, "branch": branch_name, "head_sha": state.head_sha}
        proc = self._run_git(repo_root, ["checkout", "-b", branch_name])
        if proc.returncode != 0:
            # Branch may already exist
            proc2 = self._run_git(repo_root, ["checkout", branch_name])
            if proc2.returncode != 0:
                return {"created": False, "reason": proc.stderr.strip()}
        return {"created": True, "branch": branch_name, "head_sha": state.head_sha}

    def create_checkpoint(self, repo_root: Path, label: str, *, allow_commit: bool = False) -> dict[str, Any]:
        """Create a non-destructive checkpoint (ref/head SHA, or commit only if explicitly allowed)."""
        state = self.get_state(repo_root)
        if not state.is_git_repo:
            return {"checkpoint_created": False, "reason": "Not a git repository."}

        if allow_commit and state.has_uncommitted_changes:
            self._run_git(repo_root, ["add", "-A"])
            commit_proc = self._run_git(repo_root, ["commit", "-m", f"neuron checkpoint: {label}"])
            if commit_proc.returncode == 0:
                new_state = self.get_state(repo_root)
                return {
                    "checkpoint_created": True,
                    "sha": new_state.head_sha,
                    "branch": new_state.branch,
                    "committed": True,
                }
        return {
            "checkpoint_created": True,
            "sha": state.head_sha,
            "branch": state.branch,
            "committed": False,
        }

    def generate_commit_message(self, prompt: str, changed_files: list[str]) -> str:
        summary = prompt.strip().splitlines()[0][:64] if prompt.strip() else "autonomous coding update"
        scope = ", ".join(changed_files[:4])
        if len(changed_files) > 4:
            scope += f" (+{len(changed_files) - 4} more)"
        return f"feat(neuron): {summary}\n\nModified: {scope}" if scope else f"feat(neuron): {summary}"

    def rollback_files(self, repo_root: Path, files: list[str]) -> dict[str, Any]:
        """Restore specific tracked files to HEAD without touching unrelated user edits."""
        state = self.get_state(repo_root)
        if not state.is_git_repo:
            return {"rolled_back": False, "reason": "Not a git repository."}
        restored: list[str] = []
        for rel in files:
            proc = self._run_git(repo_root, ["checkout", "--", rel])
            if proc.returncode == 0:
                restored.append(rel)
        return {"rolled_back": True, "files": restored}
