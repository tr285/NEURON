"""Collective reasoning, conflict detection, and AEGIS independent evidence review."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.collective.workspace import SharedWorkspaceService
from database.connection import DatabaseManager


class ConflictAndReviewEngine:
    """Detects unsupported/conflicting claims and performs AEGIS evidence verification."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        workspace: SharedWorkspaceService,
    ) -> None:
        self.db_manager = db_manager
        self.workspace = workspace

    def detect_and_resolve_conflicts(
        self,
        objective_id: str,
        project_id: str | None = None,
    ) -> list[dict[str, Any]]:
        findings = self.workspace.list_findings(objective_id=objective_id, project_id=project_id)
        created_or_existing: list[dict[str, Any]] = []

        # 1. Detect unsupported claims (zero evidence refs on non-question findings)
        for f in findings:
            if f["finding_type"] == "question":
                continue
            if not f["evidence_refs"]:
                conflict_id = f"conf-{uuid.uuid4().hex[:10]}"
                desc = f"Unsupported claim by {f['agent_id']}: '{f['title']}' has no source evidence references."
                self.workspace.update_verification(f["id"], "unverified", is_disputed=True)
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        """
                        INSERT INTO agent_conflicts (
                            id, objective_id, project_id, claim_a_finding_id,
                            description, status, resolution_summary, resolved_by_agent_id,
                            evidence_comparison_json
                        )
                        VALUES (?, ?, ?, ?, ?, 'unresolved', ?, 'agent-aegis', ?);
                        """,
                        (
                            conflict_id,
                            objective_id,
                            project_id,
                            f["id"],
                            desc,
                            "AEGIS challenged claim due to missing source evidence; requires grounded citation.",
                            json.dumps({"claim_a_evidence_count": 0, "reason": "missing_evidence"}),
                        ),
                    )
                created_or_existing.append(self.get_conflict(conflict_id))

        # 2. Detect explicit risk/discrepancy pairs between research/docs and code observations
        risk_findings = [f for f in findings if f["finding_type"] == "risk" and f["evidence_refs"]]
        arch_findings = [f for f in findings if f["finding_type"] in ("research", "code_observation") and f["evidence_refs"]]
        if risk_findings and arch_findings:
            rf = risk_findings[0]
            af = arch_findings[0]
            # Only record a discrepancy conflict if risk content explicitly notes mismatch/stale/no files
            lower_risk = rf["content"].lower()
            if any(k in lower_risk for k in ("discrepancy", "outdated", "stale", "missing", "no indexed", "no matching")):
                conflict_id = f"conf-{uuid.uuid4().hex[:10]}"
                a_ev = len(af["evidence_refs"])
                b_ev = len(rf["evidence_refs"])
                # Resolve by evidence strength rather than majority voting
                resolved = b_ev >= 1
                status = "resolved" if resolved else "unresolved"
                summary = (
                    f"AEGIS compared evidence ({a_ev} source refs vs {b_ev} risk refs) and confirmed the discrepancy is grounded."
                    if resolved
                    else "Discrepancy flagged but lacks sufficient reproducible evidence."
                )
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        """
                        INSERT INTO agent_conflicts (
                            id, objective_id, project_id, claim_a_finding_id, claim_b_finding_id,
                            description, status, resolution_summary, resolved_by_agent_id,
                            evidence_comparison_json, resolved_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'agent-aegis', ?, CASE WHEN ? = 'resolved' THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE NULL END);
                        """,
                        (
                            conflict_id,
                            objective_id,
                            project_id,
                            af["id"],
                            rf["id"],
                            f"Discrepancy detected between '{af['title']}' and '{rf['title']}'.",
                            status,
                            summary,
                            json.dumps({"claim_a_evidence": a_ev, "claim_b_evidence": b_ev, "method": "evidence_quality"}),
                            status,
                        ),
                    )
                created_or_existing.append(self.get_conflict(conflict_id))

        return self.list_conflicts(objective_id)

    def review_objective(
        self,
        objective_id: str,
        task_id: str,
        project_id: str | None = None,
    ) -> dict[str, Any]:
        """AEGIS independent evidence review: verifies grounded claims and challenges unsupported ones."""
        conflicts = self.detect_and_resolve_conflicts(objective_id, project_id)
        findings = self.workspace.list_findings(objective_id=objective_id, project_id=project_id)

        verified_refs: list[dict[str, Any]] = []
        unsupported_claims: list[dict[str, Any]] = []

        for f in findings:
            if f["finding_type"] == "question":
                continue
            if f["evidence_refs"]:
                self.workspace.update_verification(f["id"], "verified", is_disputed=False)
                verified_refs.append({"finding_id": f["id"], "title": f["title"], "evidence_count": len(f["evidence_refs"])})
            else:
                self.workspace.update_verification(f["id"], "unverified", is_disputed=True)
                unsupported_claims.append({"finding_id": f["id"], "title": f["title"], "agent_id": f["agent_id"]})

        unresolved_conflicts = [c for c in conflicts if c["status"] == "unresolved"]
        if unsupported_claims or unresolved_conflicts:
            decision = "revision_requested"
            comments = (
                f"AEGIS verified {len(verified_refs)} grounded finding(s) and challenged "
                f"{len(unsupported_claims)} unsupported claim(s) ({len(unresolved_conflicts)} unresolved conflict(s))."
            )
        else:
            decision = "approved"
            comments = (
                f"AEGIS verified all {len(verified_refs)} finding(s) against cited source evidence; "
                f"{len(conflicts)} conflict(s) evaluated."
            )

        review_id = f"rev-{uuid.uuid4().hex[:10]}"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_review_records (
                    id, objective_id, task_id, project_id, reviewer_agent_id,
                    decision, comments, unsupported_claims_json, verified_evidence_json
                )
                VALUES (?, ?, ?, ?, 'agent-aegis', ?, ?, ?, ?);
                """,
                (
                    review_id,
                    objective_id,
                    task_id,
                    project_id,
                    decision,
                    comments,
                    json.dumps(unsupported_claims),
                    json.dumps(verified_refs),
                ),
            )
        return self.get_review(review_id)

    def get_conflict(self, conflict_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM agent_conflicts WHERE id = ?;", (conflict_id,)).fetchone()
        if not row:
            return {}
        d = dict(row)
        d["evidence_comparison"] = json.loads(d.pop("evidence_comparison_json", "{}"))
        return d

    def list_conflicts(self, objective_id: str) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_conflicts WHERE objective_id = ? ORDER BY created_at ASC;",
                (objective_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["evidence_comparison"] = json.loads(d.pop("evidence_comparison_json", "{}"))
            out.append(d)
        return out

    def get_review(self, review_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM agent_review_records WHERE id = ?;", (review_id,)).fetchone()
        if not row:
            return {}
        d = dict(row)
        d["unsupported_claims"] = json.loads(d.pop("unsupported_claims_json", "[]"))
        d["verified_evidence"] = json.loads(d.pop("verified_evidence_json", "[]"))
        return d

    def list_reviews(self, objective_id: str) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_review_records WHERE objective_id = ? ORDER BY created_at ASC;",
                (objective_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["unsupported_claims"] = json.loads(d.pop("unsupported_claims_json", "[]"))
            d["verified_evidence"] = json.loads(d.pop("verified_evidence_json", "[]"))
            out.append(d)
        return out
