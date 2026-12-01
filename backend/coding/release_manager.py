"""Phase 13 Release Management Engine."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.core.exceptions import ResourceNotFoundError, SecurityBoundaryError
from database.connection import DatabaseManager


class ReleaseManager:
    """Prepares release checklists, release notes, and approval-gated release candidates."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def prepare_release_candidate(
        self,
        *,
        project_id: str,
        version: str,
        build_passed: bool,
        tests_passed: bool,
        security_passed: bool,
        docs_present: bool,
    ) -> dict[str, Any]:
        checklist = {
            "production_build_verified": build_passed,
            "automated_tests_passed": tests_passed,
            "security_scan_clean": security_passed,
            "documentation_present": docs_present,
        }
        all_ready = all(checklist.values())
        status = "ready_for_approval" if all_ready else "blocked"

        with self.db_manager.connection() as conn:
            tasks = conn.execute(
                """
                SELECT prompt, result_summary, status
                FROM coding_tasks
                WHERE project_id = ? AND status IN ('completed', 'completed_unverified')
                ORDER BY created_at DESC LIMIT 10;
                """,
                (project_id,),
            ).fetchall()

        notes_lines = [f"# Release {version}", "", "## Verified Changes"]
        if tasks:
            for t in tasks:
                notes_lines.append(f"- {t['result_summary'] or t['prompt'][:80]} ({t['status']})")
        else:
            notes_lines.append("- Baseline project release candidate prepared.")
        release_notes = "\n".join(notes_lines)

        rid = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO release_candidates (
                    id, project_id, version, status, checklist_json, release_notes, approved
                )
                VALUES (?, ?, ?, ?, ?, ?, 0);
                """,
                (rid, project_id, version, status, json.dumps(checklist), release_notes),
            )
        return self.get_release(rid)

    def get_release(self, release_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM release_candidates WHERE id = ?;", (release_id,)
            ).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Release candidate '{release_id}' not found.")
        d = dict(row)
        d["approved"] = bool(d["approved"])
        d["checklist"] = json.loads(d.pop("checklist_json", "{}"))
        return d

    def approve_release(self, release_id: str, user_approved: bool = False) -> dict[str, Any]:
        if not user_approved:
            raise SecurityBoundaryError("Release approval requires explicit user permission.")
        rel = self.get_release(release_id)
        if rel["status"] == "blocked":
            raise SecurityBoundaryError("Cannot approve a blocked release candidate.")
        with self.db_manager.transaction() as conn:
            conn.execute(
                "UPDATE release_candidates SET approved = 1, status = 'approved' WHERE id = ?;",
                (release_id,),
            )
        return self.get_release(release_id)

    def list_releases(self, project_id: str) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM release_candidates WHERE project_id = ? ORDER BY created_at DESC;",
                (project_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["approved"] = bool(d["approved"])
            d["checklist"] = json.loads(d.pop("checklist_json", "{}"))
            out.append(d)
        return out
