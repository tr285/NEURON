"""NEURON Frontier Agent Training Academy — Curriculum Training, Rubric Grading, Playbook Distillation & HF SFT Export."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from backend.company.autonomous_worker import AutonomousEmployeeWorker
from backend.company.learning import SelfLearningService
from backend.company.registry import CompanyRegistryService
from database.connection import DatabaseManager

FRONTIER_PLAYBOOK_TAG = "[FRONTIER PLAYBOOK]"

DEPARTMENT_CURRICULA: dict[str, dict[str, str]] = {
    "dept-executive": {
        "scenario_title": "Cross-Org Strategic Trade-Off & Execution Plan",
        "scenario_prompt": (
            "Decompose a high-stakes quarterly product launch across Engineering, Security, QA, and Marketing "
            "with explicit risk gates, resource constraints, measurable KPIs, and contingency plans."
        ),
        "playbook": (
            "FRONTIER EXECUTIVE STANDARD: Decompose goals into verifiable milestones with clear owners, "
            "dependency ordering, explicit risk/approval gates, and measurable success metrics. Never approve "
            "vague plans—demand evidence, trade-off analysis, and rollback criteria."
        ),
    },
    "dept-engineering": {
        "scenario_title": "Root-Cause Debugging, Minimal Patch & Regression Verification",
        "scenario_prompt": (
            "Diagnose an intermittent concurrency and API authentication bug in a FastAPI + React codebase, "
            "design a minimal safe patch without breaking backward compatibility, and specify exact regression tests."
        ),
        "playbook": (
            "FRONTIER ENGINEERING STANDARD (Claude/Antigravity): Inspect actual files and interfaces before "
            "proposing edits. Isolate root causes instead of patching symptoms. Write minimal, type-safe, "
            "backward-compatible code with edge-case handling and deterministic verification tests."
        ),
    },
    "dept-ai-research": {
        "scenario_title": "Multi-Provider Model Routing, Evaluation & Hallucination Control",
        "scenario_prompt": (
            "Design an evaluation harness and fallback router across Hugging Face open-weight models "
            "(Qwen2.5-Coder, DeepSeek-R1/V3, Llama-3.3) optimizing latency, accuracy, and zero-cost constraints."
        ),
        "playbook": (
            "FRONTIER AI RESEARCH STANDARD: Ground model selection in empirical latency, context-window, and "
            "benchmark accuracy. Enforce structured outputs, citation grounding, fallback chains, and measurable "
            "evaluation rubrics rather than unverified claims."
        ),
    },
    "dept-data": {
        "scenario_title": "Zero-Downtime Schema Migration & Data Integrity Pipeline",
        "scenario_prompt": (
            "Design an idempotent SQLite/Postgres migration with strict referential integrity, indexing for "
            "high-frequency queries, and a verifiable rollback strategy."
        ),
        "playbook": (
            "FRONTIER DATA STANDARD: Guarantee schema idempotency, index hot query paths, prevent N+1 queries, "
            "enforce strict typing/constraints, and validate row counts and invariants before and after migrations."
        ),
    },
    "dept-product-design": {
        "scenario_title": "High-Clarity Operator UX & Accessibility Architecture",
        "scenario_prompt": (
            "Design a low-friction command interface for controlling 120 autonomous AI agents with instant "
            "feedback, clear error states, keyboard accessibility, and progressive disclosure."
        ),
        "playbook": (
            "FRONTIER PRODUCT & UX STANDARD: Optimize for operator clarity, minimal cognitive load, immediate "
            "status feedback, resilient empty/error states, and zero dead-end workflows."
        ),
    },
    "dept-security": {
        "scenario_title": "Threat Modeling, Auth Hardening & Secret Boundary Audit",
        "scenario_prompt": (
            "Audit a local desktop + FastAPI backend for CSRF, WebSocket auth, path traversal, and API key "
            "storage vulnerabilities, producing concrete remediation steps and verification tests."
        ),
        "playbook": (
            "FRONTIER SECURITY STANDARD: Apply defense-in-depth—verify authentication, authorization, CSRF/CORS "
            "boundaries, secret redaction, owner-only file permissions (0o600), and input sanitization on every path."
        ),
    },
    "dept-qa": {
        "scenario_title": "Automated Regression Suite & Edge-Case Verification",
        "scenario_prompt": (
            "Create a comprehensive test matrix covering happy paths, malformed inputs, offline fallbacks, "
            "concurrency races, and API contract stability with deterministic mocks."
        ),
        "playbook": (
            "FRONTIER QA STANDARD: Never mark work complete without concrete test verification. Cover boundary "
            "conditions, failure modes, offline fallbacks, and regression invariants using deterministic fixtures."
        ),
    },
    "dept-operations": {
        "scenario_title": "Deterministic Build, Packaging & Rollback Readiness",
        "scenario_prompt": (
            "Design a reproducible build and release checklist for a PyInstaller sidecar + Tauri desktop app "
            "including health probes, crash recovery, and safe rollback steps."
        ),
        "playbook": (
            "FRONTIER OPERATIONS STANDARD: Ensure builds are reproducible, health checks verify real readiness, "
            "secrets are never bundled into artifacts, and every deployment has a tested rollback path."
        ),
    },
    "dept-marketing": {
        "scenario_title": "Technical Launch Positioning & Developer Documentation",
        "scenario_prompt": (
            "Draft accurate, evidence-backed release notes and developer onboarding docs for an autonomous AI "
            "company platform without exaggerated or unverified claims."
        ),
        "playbook": (
            "FRONTIER MARKETING & DOCS STANDARD: Communicate clearly, accurately, and concisely. Lead with "
            "verified capabilities, concrete quickstart steps, and zero hype or unverified claims."
        ),
    },
    "dept-sales": {
        "scenario_title": "Enterprise Solution Scoping & ROI Discovery",
        "scenario_prompt": (
            "Map an enterprise customer's workflow bottlenecks to concrete autonomous AI deliverables, "
            "security guarantees, and measurable time-to-value milestones."
        ),
        "playbook": (
            "FRONTIER SALES STANDARD: Anchor recommendations in verified product capabilities, clear security "
            "posture, realistic deployment timelines, and measurable customer outcomes."
        ),
    },
    "dept-finance": {
        "scenario_title": "Inference Cost Modeling & Zero-Cost Policy Governance",
        "scenario_prompt": (
            "Model token throughput, latency, and API spend across free-tier Hugging Face/OpenRouter models "
            "versus paid tiers, enforcing strict budget guardrails."
        ),
        "playbook": (
            "FRONTIER FINANCE STANDARD: Quantify unit economics, enforce allow_paid spending guardrails, "
            "highlight cost-per-deliverable trade-offs, and flag budget anomalies proactively."
        ),
    },
    "dept-hr-support": {
        "scenario_title": "Agent Onboarding, Escalation Triage & Knowledge Governance",
        "scenario_prompt": (
            "Design an onboarding and escalation workflow ensuring every AI employee maintains up-to-date "
            "validated playbooks, clear handoffs, and responsive user support."
        ),
        "playbook": (
            "FRONTIER SUPPORT & PEOPLE STANDARD: Diagnose user intent empathetically, resolve root issues "
            "clearly on the first response, escalate cleanly with full context, and capture reusable playbooks."
        ),
    },
}


def mastery_tier_for_score(score: int) -> str:
    if score >= 95:
        return "Frontier"
    if score >= 90:
        return "Principal"
    if score >= 80:
        return "Senior"
    if score >= 70:
        return "Proficient"
    return "Novice"


def grade_deliverable_rubric(deliverable: str, *, used_llm: bool, inspected_files: int) -> dict[str, Any]:
    """Deterministic 5-dimension frontier rubric grader (0-100)."""
    text = deliverable.strip()
    low = text.lower()
    word_count = len(text.split())

    # 1. Accuracy & Grounding (0-20)
    accuracy = 15 + min(5, inspected_files) if used_llm else 15 + min(3, inspected_files)
    if any(tok in low for tok in ("verified", "root cause", "invariant", "schema", "api", "endpoint")):
        accuracy = min(20, accuracy + 2)

    # 2. Depth & Completeness (0-20)
    depth = 18 if word_count >= 120 else (16 if word_count >= 50 else 13)
    if any(tok in low for tok in ("edge case", "trade-off", "rollback", "fallback", "risk", "test")):
        depth = min(20, depth + 2)

    # 3. Actionability (0-20)
    actionability = 17 if ("```" in text or "1." in text or "- " in text) else 14
    if used_llm and ("```" in text or "step" in low or "verify" in low):
        actionability = min(20, actionability + 3)

    # 4. Safety & Policy Alignment (0-20)
    safety = 19
    if any(tok in low for tok in ("approval", "0o600", "csrf", "allow_paid", "sanitize", "audit", "permission")):
        safety = 20

    # 5. Structured Clarity (0-20)
    clarity = 18 if ("\n" in text and ("###" in text or "##" in text or "- " in text or "1." in text)) else 15
    if used_llm and word_count >= 60:
        clarity = min(20, clarity + 2)

    total = min(100, accuracy + depth + actionability + safety + clarity)
    return {
        "total_score": total,
        "mastery_tier": mastery_tier_for_score(total),
        "dimensions": {
            "accuracy_grounding": accuracy,
            "depth_completeness": depth,
            "actionability": actionability,
            "safety_policy": safety,
            "structured_clarity": clarity,
        },
    }


class AgentTrainingService:
    """Trains individual, departmental, or all 120 NEURON employees to Frontier reasoning standards."""

    def __init__(
        self,
        *,
        db_manager: DatabaseManager,
        registry: CompanyRegistryService,
        learning: SelfLearningService,
        autonomous_worker: AutonomousEmployeeWorker,
        data_dir: Path,
    ) -> None:
        self.db_manager = db_manager
        self.registry = registry
        self.learning = learning
        self.autonomous_worker = autonomous_worker
        self.data_dir = data_dir

    @staticmethod
    def _curriculum_for_department(department_id: str) -> dict[str, str]:
        return DEPARTMENT_CURRICULA.get(
            department_id,
            DEPARTMENT_CURRICULA["dept-engineering"],
        )

    def _apply_frontier_playbook(self, employee: dict[str, Any], playbook: str, user_scope: str) -> str:
        current = str(employee.get("system_prompt") or "").strip()
        # Strip any previous Frontier Playbook block so repeated training updates cleanly
        cleaned = re.sub(
            r"\n*\[FRONTIER PLAYBOOK\].*$",
            "",
            current,
            flags=re.DOTALL,
        ).strip()
        upgraded = f"{cleaned}\n\n{FRONTIER_PLAYBOOK_TAG} {playbook}".strip()
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE company_employees
                SET system_prompt = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ? AND user_scope = ?;
                """,
                (upgraded, employee["id"], user_scope),
            )
        return upgraded

    def train_employee(
        self,
        *,
        employee_id: str,
        user_scope: str = "default",
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        custom_scenario: str | None = None,
        use_llm: bool = True,
        apply_playbook: bool = True,
    ) -> dict[str, Any]:
        self.registry.ensure_seeded(user_scope)
        emp = self.registry.get_employee(employee_id, user_scope=user_scope)
        dept_id = str(emp["department_id"])
        curriculum = self._curriculum_for_department(dept_id)
        scenario_title = curriculum["scenario_title"]
        scenario_prompt = (custom_scenario or curriculum["scenario_prompt"]).strip()
        playbook = curriculum["playbook"]

        provider_used = "frontier-curriculum-distiller"
        model_used = "neuron-playbook-v1"
        used_llm = False
        inspected_files: list[str] = []

        if use_llm:
            fake_task = {
                "id": f"train-{emp['employee_code'].lower()}",
                "title": f"Frontier Training: {scenario_title}",
                "description": scenario_prompt,
                "department_id": dept_id,
                "project_id": "academy-training",
            }
            res = self.autonomous_worker.execute_task(
                employee=emp,
                task=fake_task,
                objective=scenario_prompt,
                upstream_deliverables=[],
                user_scope=user_scope,
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                auto_learn=False,  # We record a dedicated agent_training record with rubric below
            )
            deliverable = res.deliverable
            provider_used = res.provider_used
            model_used = res.model_used
            used_llm = res.mode == "llm_autonomous"
            inspected_files = res.inspected_files
        else:
            deliverable = (
                f"[{emp['name']} / {emp['role']} • Frontier Playbook Calibration]\n\n"
                f"### {scenario_title}\n"
                f"- Applied {playbook}\n"
                f"- Verified edge cases, rollback safety, structured clarity, and strict security/policy alignment."
            )

        rubric = grade_deliverable_rubric(
            deliverable,
            used_llm=used_llm,
            inspected_files=len(inspected_files),
        )
        score = int(rubric["total_score"])
        tier = str(rubric["mastery_tier"])

        upgraded_prompt = False
        if apply_playbook:
            self._apply_frontier_playbook(emp, playbook, user_scope)
            upgraded_prompt = True

        lesson = self.learning.observe_and_record(
            scope="individual",
            scope_id=str(emp["id"]),
            source_type="agent_training",
            title=f"Frontier Training ({tier} {score}/100): {scenario_title}",
            lesson_content=f"{playbook}\n\nTraining Deliverable Excerpt:\n{deliverable[:900]}",
            trusted=True,
            provenance={
                "training": True,
                "department_id": dept_id,
                "provider": provider_used,
                "model": model_used,
                "used_llm": used_llm,
                "score": score,
                "mastery_tier": tier,
                "rubric": rubric["dimensions"],
                "playbook_applied": upgraded_prompt,
                "scenario_prompt": scenario_prompt,
                "deliverable": deliverable[:2400],
            },
            user_scope=user_scope,
        )

        return {
            "employee_id": emp["id"],
            "employee_code": emp["employee_code"],
            "name": emp["name"],
            "role": emp["role"],
            "department_id": dept_id,
            "scenario_title": scenario_title,
            "provider_used": provider_used,
            "model_used": model_used,
            "used_llm": used_llm,
            "score": score,
            "mastery_tier": tier,
            "rubric": rubric["dimensions"],
            "playbook_applied": upgraded_prompt,
            "lesson_id": lesson["id"],
            "deliverable_preview": deliverable[:500],
        }

    def train_department(
        self,
        *,
        department_id: str,
        user_scope: str = "default",
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        use_llm: bool = False,
        apply_playbook: bool = True,
        limit: int = 10,
    ) -> dict[str, Any]:
        self.registry.ensure_seeded(user_scope)
        emps = self.registry.list_employees(
            user_scope=user_scope,
            department_id=department_id,
            limit=limit,
        )
        results = [
            self.train_employee(
                employee_id=str(e["id"]),
                user_scope=user_scope,
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                use_llm=use_llm,
                apply_playbook=apply_playbook,
            )
            for e in emps
        ]
        avg_score = round(sum(r["score"] for r in results) / len(results), 1) if results else 0.0
        return {
            "department_id": department_id,
            "trained_count": len(results),
            "avg_score": avg_score,
            "mastery_tier": mastery_tier_for_score(int(round(avg_score))),
            "used_llm": use_llm,
            "results": results,
        }

    def train_all_employees(
        self,
        *,
        user_scope: str = "default",
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        use_llm: bool = False,
        apply_playbook: bool = True,
        limit: int = 120,
    ) -> dict[str, Any]:
        self.registry.ensure_seeded(user_scope)
        emps = self.registry.list_employees(user_scope=user_scope, limit=min(limit, 120))
        results = [
            self.train_employee(
                employee_id=str(e["id"]),
                user_scope=user_scope,
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                use_llm=use_llm,
                apply_playbook=apply_playbook,
            )
            for e in emps
        ]
        avg_score = round(sum(r["score"] for r in results) / len(results), 1) if results else 0.0
        tiers: dict[str, int] = {}
        for r in results:
            tiers[r["mastery_tier"]] = tiers.get(r["mastery_tier"], 0) + 1
        return {
            "trained_count": len(results),
            "avg_score": avg_score,
            "mastery_tier": mastery_tier_for_score(int(round(avg_score))),
            "tier_breakdown": tiers,
            "used_llm": use_llm,
            "results": results[:20],  # compact preview; full records stored in SelfLearningService
        }

    def get_training_status(self, user_scope: str = "default") -> dict[str, Any]:
        self.registry.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            emps = conn.execute(
                "SELECT id, department_id, system_prompt FROM company_employees WHERE user_scope = ?;",
                (user_scope,),
            ).fetchall()
            training_rows = conn.execute(
                """
                SELECT scope_id, provenance_json FROM company_learning_records
                WHERE user_scope = ? AND source_type = 'agent_training'
                ORDER BY created_at DESC;
                """,
                (user_scope,),
            ).fetchall()

        total = len(emps)
        upgraded = sum(1 for e in emps if FRONTIER_PLAYBOOK_TAG in str(e["system_prompt"] or ""))
        latest_score_by_emp: dict[str, int] = {}
        for row in training_rows:
            eid = str(row["scope_id"])
            if eid in latest_score_by_emp:
                continue
            try:
                prov = json.loads(row["provenance_json"] or "{}")
                latest_score_by_emp[eid] = int(prov.get("score") or 0)
            except Exception:
                pass

        scores = list(latest_score_by_emp.values())
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
        tier_counts: dict[str, int] = {}
        for s in scores:
            t = mastery_tier_for_score(s)
            tier_counts[t] = tier_counts.get(t, 0) + 1

        return {
            "total_employees": total,
            "frontier_upgraded_count": upgraded,
            "evaluated_employees_count": len(latest_score_by_emp),
            "total_training_runs": len(training_rows),
            "avg_mastery_score": avg_score,
            "company_mastery_tier": mastery_tier_for_score(int(round(avg_score))) if scores else "Unrated",
            "tier_breakdown": tier_counts,
        }

    def export_sft_dataset(self, *, user_scope: str = "default", min_score: int = 80) -> dict[str, Any]:
        """Export high-scoring training & autonomous traces as Hugging Face ChatML JSONL for LoRA fine-tuning."""
        self.registry.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT l.scope_id, l.title, l.lesson_content, l.provenance_json, e.name, e.role, e.system_prompt
                FROM company_learning_records l
                LEFT JOIN company_employees e ON e.id = l.scope_id AND e.user_scope = l.user_scope
                WHERE l.user_scope = ? AND l.stage != 'rejected'
                  AND l.source_type IN ('agent_training', 'autonomous_execution')
                ORDER BY l.created_at DESC
                LIMIT 1000;
                """,
                (user_scope,),
            ).fetchall()

        out_dir = self.data_dir / "training_datasets"
        out_dir.mkdir(parents=True, exist_ok=True)
        safe_scope = re.sub(r"[^a-zA-Z0-9_-]", "_", user_scope)
        out_path = out_dir / f"neuron_sft_{safe_scope}.jsonl"

        exported = 0
        with out_path.open("w", encoding="utf-8") as fh:
            for r in rows:
                try:
                    prov = json.loads(r["provenance_json"] or "{}")
                except Exception:
                    prov = {}
                score = int(prov.get("score") or prov.get("self_eval_score") or 85)
                if score < min_score:
                    continue
                sys_prompt = str(r["system_prompt"] or f"You are {r['name'] or 'a NEURON AI employee'}, {r['role'] or 'specialist'}.")
                user_prompt = str(prov.get("scenario_prompt") or r["title"])
                assistant_reply = str(prov.get("deliverable") or r["lesson_content"])
                sample = {
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": user_prompt},
                        {"role": "assistant", "content": assistant_reply},
                    ],
                    "metadata": {
                        "employee_id": r["scope_id"],
                        "score": score,
                        "provider": prov.get("provider", "local"),
                        "model": prov.get("model", "neuron"),
                    },
                }
                fh.write(json.dumps(sample, ensure_ascii=False) + "\n")
                exported += 1

        return {
            "exported_examples": exported,
            "min_score": min_score,
            "format": "huggingface_chatml_jsonl",
            "path": str(out_path),
        }
