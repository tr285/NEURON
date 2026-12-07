"""Phase 9.7 Digital Organization, Role Behavior, Manager-CEO Reporting & Meetings."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.core.events import EventBus
from backend.core.exceptions import NeuronError, ResourceNotFoundError
from backend.lab.voice import VoiceService
from database.connection import DatabaseManager

DEFAULT_ORG_MEMBERS: tuple[dict[str, Any], ...] = (
    # Human Leadership & Team (5)
    {
        "id": "emp-tukaram",
        "world_agent_id": "emp-tukaram",
        "name": "TUKARAM",
        "employee_type": "human",
        "role": "CEO & Founder",
        "department": "Executive",
        "reports_to_id": None,
        "reference_image_path": "assets/character-references/tukaram_reference.jpg",
        "character_asset_path": "/models/employees/tukaram.glb",
        "workstation_location_id": "exec_office",
        "appearance_spec": {
            "hair": "Dark straight hair parted cleanly to the side",
            "facial_hair": "Mustache and trimmed chin/jawline beard",
            "clothing": "Crisp white collared shirt with rolled sleeves, dark formal trousers, blue RFID lanyard",
            "footwear": "Dark dress shoes",
            "limitation": "Single front-facing torso-up reference; lower body trousers/shoes standardized",
        },
    },
    {
        "id": "emp-yash",
        "world_agent_id": "emp-yash",
        "name": "YASH",
        "employee_type": "human",
        "role": "Operations Manager",
        "department": "Management",
        "reports_to_id": "emp-tukaram",
        "reference_image_path": "assets/character-references/yash_reference.png",
        "character_asset_path": "/models/employees/yash.glb",
        "workstation_location_id": "ops_bay",
        "appearance_spec": {
            "hair": "Dark wavy hair styled upward with tapered sides",
            "facial_hair": "Light mustache and subtle jaw stubble",
            "clothing": "Tailored charcoal-grey blazer over crisp white collared shirt, dark dress trousers",
            "accessories": "Dark-tinted metal-frame sunglasses",
            "footwear": "Dark dress shoes",
            "limitation": "Single waist-up 3/4 portrait; eyes behind sunglasses, trousers/shoes standardized",
        },
    },
    {
        "id": "emp-vaishu",
        "world_agent_id": "emp-vaishu",
        "name": "VAISHU",
        "employee_type": "human",
        "role": "Developer",
        "department": "Development",
        "reports_to_id": "emp-yash",
        "reference_image_path": "assets/character-references/vaishu_reference.png",
        "character_asset_path": "/models/employees/vaishu.glb",
        "workstation_location_id": "dev_bay_vaishu",
        "appearance_spec": {
            "hair": "Long dark straight hair flowing past shoulders",
            "facial_hair": "None",
            "clothing": "Black square-neck top under open cream cable-knit cardigan, blue flared denim jeans",
            "footwear": "Cream/white perforated clogs",
            "limitation": "Single 3/4 seated photograph; exact 3D facial geometry approximated",
        },
    },
    {
        "id": "emp-shrushti",
        "world_agent_id": "emp-shrushti",
        "name": "SHRUSHTI",
        "employee_type": "human",
        "role": "Analyst",
        "department": "Analysis",
        "reports_to_id": "emp-yash",
        "reference_image_path": "assets/character-references/shrushti_reference.png",
        "character_asset_path": "/models/employees/shrushti.glb",
        "workstation_location_id": "analytics_bay_shrushti",
        "appearance_spec": {
            "hair": "Dark straight hair tied back into a low ponytail over shoulder",
            "facial_hair": "None",
            "clothing": "Cream knit sweater with thin horizontal red stripes, dark trousers",
            "accessories": "Small stud earring",
            "footwear": "Dark casual flats/shoes",
            "limitation": "Single side/3/4 profile photograph; lower legs out of frame",
        },
    },
    {
        "id": "emp-harshal",
        "world_agent_id": "emp-harshal",
        "name": "HARSHAL",
        "employee_type": "human",
        "role": "Hiring Recruiter",
        "department": "Recruitment",
        "reports_to_id": "emp-yash",
        "reference_image_path": "assets/character-references/harshal_reference.png",
        "character_asset_path": "/models/employees/harshal.glb",
        "workstation_location_id": "recruitment_bay_harshal",
        "appearance_spec": {
            "hair": "Thick dark hair swept slightly to the side",
            "facial_hair": "Full trimmed dark beard and mustache",
            "clothing": "White-and-blue/teal plaid checked collared shirt (rolled forearms), blue denim jeans",
            "accessories": "Dark circular wristwatch on left wrist, silver band on right wrist",
            "footwear": "Dark-grey and white athletic sneakers",
            "limitation": "Single front-facing seated photograph; exact 3D facial geometry approximated",
        },
    },
    # Existing 6 AI Agents
    {
        "id": "agent-orion",
        "world_agent_id": "agent-orion",
        "name": "ORION",
        "employee_type": "ai_agent",
        "role": "Coordinator",
        "department": "AI Intelligence",
        "reports_to_id": "emp-tukaram",
        "reference_image_path": None,
        "character_asset_path": "/models/agents/readyplayer.me.glb",
        "workstation_location_id": "agent_control_center",
        "appearance_spec": {"type": "AI Coordinator Avatar"},
    },
    {
        "id": "agent-atlas",
        "world_agent_id": "agent-atlas",
        "name": "ATLAS",
        "employee_type": "ai_agent",
        "role": "Researcher",
        "department": "AI Intelligence",
        "reports_to_id": "agent-orion",
        "reference_image_path": None,
        "character_asset_path": "/models/agents/readyplayer.me.glb",
        "workstation_location_id": "research_district",
        "appearance_spec": {"type": "AI Researcher Avatar"},
    },
    {
        "id": "agent-nova",
        "world_agent_id": "agent-nova",
        "name": "NOVA",
        "employee_type": "ai_agent",
        "role": "Developer",
        "department": "Development",
        "reports_to_id": "agent-orion",
        "reference_image_path": None,
        "character_asset_path": "/models/agents/readyplayer.me.glb",
        "workstation_location_id": "development_district",
        "appearance_spec": {"type": "AI Developer Avatar"},
    },
    {
        "id": "agent-echo",
        "world_agent_id": "agent-echo",
        "name": "ECHO",
        "employee_type": "ai_agent",
        "role": "Analyst",
        "department": "Analysis",
        "reports_to_id": "agent-orion",
        "reference_image_path": None,
        "character_asset_path": "/models/agents/readyplayer.me.glb",
        "workstation_location_id": "analysis_district",
        "appearance_spec": {"type": "AI Analyst Avatar"},
    },
    {
        "id": "agent-sage",
        "world_agent_id": "agent-sage",
        "name": "SAGE",
        "employee_type": "ai_agent",
        "role": "Memory Keeper",
        "department": "AI Intelligence",
        "reports_to_id": "agent-orion",
        "reference_image_path": None,
        "character_asset_path": "/models/agents/readyplayer.me.glb",
        "workstation_location_id": "memory_library",
        "appearance_spec": {"type": "AI Memory Keeper Avatar"},
    },
    {
        "id": "agent-aegis",
        "world_agent_id": "agent-aegis",
        "name": "AEGIS",
        "employee_type": "ai_agent",
        "role": "Reviewer",
        "department": "AI Intelligence",
        "reports_to_id": "agent-orion",
        "reference_image_path": None,
        "character_asset_path": "/models/agents/Soldier.glb",
        "workstation_location_id": "report_center",
        "appearance_spec": {"type": "AI Reviewer Avatar"},
    },
)

DEFAULT_TEST_CANDIDATES: tuple[dict[str, Any], ...] = (
    {
        "id": "cand-sim-001",
        "candidate_label": "[SIMULATED TEST] Candidate A — Python/FastAPI",
        "target_role": "Backend Engineer",
        "stage": "interview_scheduled",
        "interview_at": "2026-12-01T10:30:00Z",
        "feedback_summary": "Simulated test record for recruitment pipeline validation.",
    },
    {
        "id": "cand-sim-002",
        "candidate_label": "[SIMULATED TEST] Candidate B — Three.js/React",
        "target_role": "3D Frontend Engineer",
        "stage": "technical_review",
        "interview_at": "2026-12-02T14:00:00Z",
        "feedback_summary": "Simulated test record awaiting technical review with VAISHU.",
    },
    {
        "id": "cand-sim-003",
        "candidate_label": "[SIMULATED TEST] Candidate C — Data Analytics",
        "target_role": "Data Analyst",
        "stage": "screened",
        "interview_at": None,
        "feedback_summary": "Simulated test record in initial screening queue.",
    },
)


class OrganizationService:
    """Manages the 11-member digital organization, role behaviors, meetings, and executive reporting."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        voice_service: VoiceService | None = None,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.voice_service = voice_service
        self.event_bus = event_bus
        self.seed_organization()

    def seed_organization(self) -> None:
        """Idempotently seed all 11 organization members and simulated test recruitment records."""
        with self.db_manager.transaction() as conn:
            for m in DEFAULT_ORG_MEMBERS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO org_employees (
                        id, world_agent_id, name, employee_type, role, department,
                        reports_to_id, reference_image_path, character_asset_path,
                        workstation_location_id, availability, current_activity, appearance_spec_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'available', 'Standing by', ?);
                    """,
                    (
                        m["id"],
                        m["world_agent_id"],
                        m["name"],
                        m["employee_type"],
                        m["role"],
                        m["department"],
                        m["reports_to_id"],
                        m["reference_image_path"],
                        m["character_asset_path"],
                        m["workstation_location_id"],
                        json.dumps(m["appearance_spec"]),
                    ),
                )
            for c in DEFAULT_TEST_CANDIDATES:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO org_recruitment_candidates (
                        id, candidate_label, target_role, stage, interview_at,
                        feedback_summary, is_simulated_test_data
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 1);
                    """,
                    (
                        c["id"],
                        c["candidate_label"],
                        c["target_role"],
                        c["stage"],
                        c["interview_at"],
                        c["feedback_summary"],
                    ),
                )

    def _emit(self, event_type: str, summary: str, payload: dict[str, Any] | None = None) -> None:
        if self.event_bus:
            self.event_bus.emit(
                event_type=event_type,
                source_entity="organization",
                metadata={"summary": summary, **(payload or {})},
            )

    def list_employees(
        self,
        employee_type: str | None = None,
        department: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if employee_type:
            clauses.append("e.employee_type = ?")
            params.append(employee_type)
        if department:
            clauses.append("LOWER(e.department) = LOWER(?)")
            params.append(department)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT e.*, w.state AS world_state, w.status_message AS world_status,
                       w.current_location_id, r.name AS reports_to_name
                FROM org_employees e
                LEFT JOIN world_agents w ON w.id = e.world_agent_id
                LEFT JOIN org_employees r ON r.id = e.reports_to_id
                {where}
                ORDER BY
                    CASE e.id
                        WHEN 'emp-tukaram' THEN 1
                        WHEN 'emp-yash' THEN 2
                        WHEN 'emp-vaishu' THEN 3
                        WHEN 'emp-shrushti' THEN 4
                        WHEN 'emp-harshal' THEN 5
                        WHEN 'agent-orion' THEN 6
                        ELSE 7
                    END,
                    e.name ASC;
                """,
                tuple(params),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for row in rows:
                d = dict(row)
                d["appearance_spec"] = json.loads(d.pop("appearance_spec_json", "{}") or "{}")
                out.append(d)
            return out

    def get_organization_overview(
        self,
        employee_type: str | None = None,
        department: str | None = None,
    ) -> dict[str, Any]:
        employees = self.list_employees(employee_type=employee_type, department=department)
        with self.db_manager.connection() as conn:
            recent_comms = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT m.id, m.sender_id, s.name AS sender_name,
                           m.receiver_id, rc.name AS receiver_name,
                           m.message_content, m.message_type, m.created_at
                    FROM world_messages m
                    LEFT JOIN world_agents s ON s.id = m.sender_id
                    LEFT JOIN world_agents rc ON rc.id = m.receiver_id
                    ORDER BY m.created_at DESC LIMIT 12;
                    """
                ).fetchall()
            ]
            recent_reports = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT r.*, p.name AS prepared_by_name, rec.name AS recipient_name
                    FROM org_executive_reports r
                    LEFT JOIN org_employees p ON p.id = r.prepared_by_id
                    LEFT JOIN org_employees rec ON rec.id = r.recipient_id
                    ORDER BY r.created_at DESC LIMIT 6;
                    """
                ).fetchall()
            ]
            candidates = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM org_recruitment_candidates ORDER BY created_at DESC;"
                ).fetchall()
            ]
            meetings = self.list_meetings()
        return {
            "employees": employees,
            "counts": {
                "total": len(employees),
                "humans": sum(1 for e in employees if e["employee_type"] == "human"),
                "ai_agents": sum(1 for e in employees if e["employee_type"] == "ai_agent"),
            },
            "recent_communications": recent_comms,
            "executive_reports": recent_reports,
            "recruitment_candidates": candidates,
            "meetings": meetings,
        }

    def perform_employee_action(
        self,
        employee_id: str,
        action: str,
        project_id: str | None = None,
        note: str = "",
    ) -> dict[str, Any]:
        """Execute a genuine role-backed action for a human employee and persist state."""
        with self.db_manager.connection() as conn:
            emp = conn.execute("SELECT * FROM org_employees WHERE id = ?;", (employee_id,)).fetchone()
            if emp is None:
                raise ResourceNotFoundError(f"Employee '{employee_id}' not found")

            # Gather real backend records for grounded action output
            proj_count = conn.execute("SELECT COUNT(*) FROM projects;").fetchone()[0]
            file_count = conn.execute("SELECT COUNT(*) FROM files;").fetchone()[0]
            symbol_count = conn.execute("SELECT COUNT(*) FROM code_symbols;").fetchone()[0]
            report_count = conn.execute("SELECT COUNT(*) FROM reports;").fetchone()[0]
            pending_approvals = conn.execute(
                "SELECT COUNT(*) FROM agent_approval_requests WHERE status = 'pending';"
            ).fetchone()[0]
            cand_count = conn.execute("SELECT COUNT(*) FROM org_recruitment_candidates;").fetchone()[0]
            active_tasks = conn.execute(
                "SELECT COUNT(*) FROM agent_plan_tasks WHERE status IN ('queued', 'running');"
            ).fetchone()[0]

        emp_name = str(emp["name"])
        world_state = "Working"
        availability = "busy"
        summary = ""
        details: dict[str, Any] = {}

        if action == "idle":
            world_state = "Idle"
            availability = "available"
            summary = "Standing by"
        elif action == "complete":
            world_state = "Completed"
            availability = "available"
            summary = note or f"{emp_name} completed assigned workflow"
        elif emp_name == "VAISHU":
            summary = note or f"Inspecting {file_count} indexed files & {symbol_count} code symbols"
            details = {"files_indexed": file_count, "code_symbols": symbol_count, "collaborating_with": "NOVA"}
        elif emp_name == "SHRUSHTI":
            world_state = "Researching"
            summary = note or f"Analyzing metrics across {proj_count} projects & {report_count} reports"
            details = {"projects": proj_count, "reports": report_count, "collaborating_with": "ECHO"}
        elif emp_name == "HARSHAL":
            summary = note or f"Reviewing {cand_count} simulated test candidate records in pipeline"
            details = {"simulated_candidates": cand_count, "coordinating_with": "YASH"}
        elif emp_name == "YASH":
            world_state = "Reviewing"
            summary = note or f"Coordinating team ({active_tasks} active tasks, {pending_approvals} pending approvals)"
            details = {"active_tasks": active_tasks, "pending_approvals": pending_approvals, "reports_to": "TUKARAM"}
        elif emp_name == "TUKARAM":
            world_state = "Reviewing"
            summary = note or f"Executive oversight: {proj_count} projects, {pending_approvals} approvals"
            details = {"projects": proj_count, "pending_approvals": pending_approvals}
        else:
            summary = note or f"{emp_name} executing {action}"

        act_id = f"act-{uuid.uuid4().hex[:10]}"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE org_employees
                SET availability = ?, current_activity = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (availability, summary, employee_id),
            )
            if emp["world_agent_id"]:
                conn.execute(
                    """
                    UPDATE world_agents
                    SET state = ?, status_message = ?,
                        current_location_id = home_location_id,
                        project_id = COALESCE(?, project_id),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (world_state, summary, project_id, emp["world_agent_id"]),
                )
            conn.execute(
                """
                INSERT INTO org_activity_history (id, employee_id, activity_type, summary, details_json)
                VALUES (?, ?, ?, ?, ?);
                """,
                (act_id, employee_id, action, summary, json.dumps(details)),
            )

        self._emit("org.employee.action", f"{emp_name}: {summary}", {"employee_id": employee_id, "action": action})
        return {
            "employee_id": employee_id,
            "name": emp_name,
            "world_state": world_state,
            "availability": availability,
            "summary": summary,
            "details": details,
        }

    def generate_manager_status_report(
        self,
        prompt_text: str = "Yash, give me the organization status.",
        speak: bool = False,
    ) -> dict[str, Any]:
        """YASH compiles a grounded organization status report for TUKARAM from live DB state."""
        with self.db_manager.connection() as conn:
            employees = [dict(r) for r in conn.execute("SELECT name, employee_type, role, department, availability, current_activity FROM org_employees ORDER BY employee_type DESC, name ASC;").fetchall()]
            world_agents = [dict(r) for r in conn.execute("SELECT name, state, status_message FROM world_agents;").fetchall()]
            projects = [dict(r) for r in conn.execute("SELECT name, status FROM projects;").fetchall()]
            completed_objs = conn.execute("SELECT COUNT(*) FROM agent_objectives WHERE status = 'completed';").fetchone()[0]
            active_objs = conn.execute("SELECT COUNT(*) FROM agent_objectives WHERE status IN ('planning', 'running');").fetchone()[0]
            pending_approvals = conn.execute("SELECT COUNT(*) FROM agent_approval_requests WHERE status = 'pending';").fetchone()[0]
            open_conflicts = conn.execute("SELECT COUNT(*) FROM agent_conflicts WHERE status = 'open';").fetchone()[0]
            cand_count = conn.execute("SELECT COUNT(*) FROM org_recruitment_candidates;").fetchone()[0]

        humans = [e for e in employees if e["employee_type"] == "human"]
        ais = [e for e in employees if e["employee_type"] == "ai_agent"]
        active_ai = [a for a in world_agents if a["state"] not in ("Idle", "Completed")]

        lines = [
            "Operations Status Report from YASH to TUKARAM (CEO & Founder):",
            f"Organization: {len(humans)} human employees and {len(ais)} AI agents online ({len(active_ai)} currently active).",
            f"Projects: {len(projects)} registered; Objectives: {completed_objs} completed, {active_objs} active.",
            f"Governance: {pending_approvals} pending approvals, {open_conflicts} open evidence conflicts.",
            f"Recruitment: {cand_count} simulated test candidate records in HARSHAL's pipeline.",
        ]
        for h in humans:
            lines.append(f"- {h['name']} ({h['role']}): {h['availability']} — {h['current_activity']}")
        report_text = "\n".join(lines)

        metrics = {
            "human_count": len(humans),
            "ai_agent_count": len(ais),
            "active_agents": len(active_ai),
            "project_count": len(projects),
            "completed_objectives": completed_objs,
            "active_objectives": active_objs,
            "pending_approvals": pending_approvals,
            "open_conflicts": open_conflicts,
            "simulated_candidates": cand_count,
        }

        report_id = f"execrep-{uuid.uuid4().hex[:10]}"
        spoken_ok = False
        if speak and self.voice_service:
            spoken_text = (
                f"Tukaram, here is the organization status. "
                f"{len(humans)} human employees and {len(ais)} AI agents are online. "
                f"{len(projects)} projects registered, {completed_objs} objectives completed, "
                f"and {pending_approvals} approvals pending."
            )
            self.voice_service.speak_agent_message("emp-yash", spoken_text)
            spoken_ok = True

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO org_executive_reports (
                    id, report_type, prepared_by_id, recipient_id, prompt_text,
                    report_text, metrics_json, spoken_via_tts
                )
                VALUES (?, 'manager_status', 'emp-yash', 'emp-tukaram', ?, ?, ?, ?);
                """,
                (report_id, prompt_text, report_text, json.dumps(metrics), 1 if spoken_ok else 0),
            )
            conv_id = f"conv-{uuid.uuid4().hex[:8]}"
            conn.execute(
                "INSERT INTO world_conversations (id, title, conversation_type) VALUES (?, 'Executive Status Report', 'direct');",
                (conv_id,),
            )
            conn.execute(
                """
                INSERT INTO world_messages (id, conversation_id, sender_id, receiver_id, message_content, message_type)
                VALUES (?, ?, 'emp-yash', 'emp-tukaram', ?, 'status_report');
                """,
                (f"msg-{uuid.uuid4().hex[:10]}", conv_id, report_text),
            )
            conn.execute(
                "UPDATE org_employees SET current_activity = 'Delivered organization status report to TUKARAM' WHERE id = 'emp-yash';"
            )
            conn.execute(
                "UPDATE org_employees SET current_activity = 'Reviewing YASH organization status report' WHERE id = 'emp-tukaram';"
            )

        self._emit("org.executive_report", "YASH delivered organization status report to TUKARAM", {"report_id": report_id})
        return {
            "id": report_id,
            "prepared_by": "YASH",
            "recipient": "TUKARAM",
            "prompt_text": prompt_text,
            "report_text": report_text,
            "metrics": metrics,
            "spoken_via_tts": spoken_ok,
        }

    def create_and_run_meeting(
        self,
        *,
        title: str,
        meeting_type: str,
        called_by_id: str,
        participant_ids: list[str],
        agenda: str,
    ) -> dict[str, Any]:
        """Schedule and run a real multi-participant meeting in collaboration_center with actual DB-grounded turns."""
        if meeting_type not in ("operations", "executive", "technical", "recruitment"):
            raise NeuronError(f"Unsupported meeting_type '{meeting_type}'")
        unique_participants = list(dict.fromkeys([called_by_id, *participant_ids]))
        if len(unique_participants) < 2:
            raise NeuronError("A meeting requires at least 2 participants")

        meeting_id = f"mtg-{uuid.uuid4().hex[:10]}"
        with self.db_manager.connection() as conn:
            emp_rows = {
                r["id"]: dict(r)
                for r in conn.execute("SELECT * FROM org_employees;").fetchall()
            }
            for pid in unique_participants:
                if pid not in emp_rows:
                    raise ResourceNotFoundError(f"Participant '{pid}' not found")
            file_count = conn.execute("SELECT COUNT(*) FROM files;").fetchone()[0]
            report_count = conn.execute("SELECT COUNT(*) FROM reports;").fetchone()[0]
            cand_count = conn.execute("SELECT COUNT(*) FROM org_recruitment_candidates;").fetchone()[0]
            pending_approvals = conn.execute(
                "SELECT COUNT(*) FROM agent_approval_requests WHERE status = 'pending';"
            ).fetchone()[0]

        turns: list[tuple[str, str, str]] = [
            (called_by_id, "agenda", f"{emp_rows[called_by_id]['name']} opened '{title}': {agenda or 'Organization sync'}"),
        ]
        for pid in unique_participants:
            if pid == called_by_id:
                continue
            name = emp_rows[pid]["name"]
            if name == "VAISHU":
                turns.append((pid, "presentation", f"VAISHU technical update: {file_count} indexed project files verified; code exploration active with NOVA."))
            elif name == "SHRUSHTI":
                turns.append((pid, "presentation", f"SHRUSHTI analytics update: {report_count} technical reports tracked; trend metrics synchronized with ECHO."))
            elif name == "HARSHAL":
                turns.append((pid, "presentation", f"HARSHAL recruitment update: {cand_count} simulated test candidate records staged in pipeline."))
            elif name == "YASH":
                turns.append((pid, "discussion", f"YASH operations check: {pending_approvals} pending approvals tracked across human and AI teams."))
            elif name == "TUKARAM":
                turns.append((pid, "decision", "TUKARAM executive direction: Maintain strict approval gates for sensitive actions and keep evidence grounded."))
            else:
                turns.append((pid, "discussion", f"{name} ({emp_rows[pid]['role']}): Grounded findings aligned with agenda."))

        summary = f"Meeting '{title}' completed with {len(unique_participants)} seated participants and {len(turns)} recorded contributions."
        turns.append((called_by_id, "summary", summary))

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO org_meetings (
                    id, title, meeting_type, called_by_id, location_id, status, agenda, summary,
                    started_at, ended_at
                )
                VALUES (?, ?, ?, ?, 'collaboration_center', 'completed', ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'), strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
                """,
                (meeting_id, title, meeting_type, called_by_id, agenda, summary),
            )
            for idx, pid in enumerate(unique_participants):
                state = "presenting" if pid == called_by_id else "seated"
                conn.execute(
                    """
                    INSERT INTO org_meeting_participants (id, meeting_id, employee_id, seat_index, participant_state)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (f"mp-{uuid.uuid4().hex[:10]}", meeting_id, pid, idx, state),
                )
                conn.execute(
                    """
                    UPDATE world_agents
                    SET current_location_id = home_location_id,
                        state = 'Idle',
                        status_message = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (f"Completed meeting: {title}", emp_rows[pid]["world_agent_id"]),
                )
                conn.execute(
                    "UPDATE org_employees SET availability = 'available', current_activity = ? WHERE id = ?;",
                    (f"Completed meeting: {title}", pid),
                )
            for speaker_id, msg_type, content in turns:
                conn.execute(
                    """
                    INSERT INTO org_meeting_messages (id, meeting_id, speaker_id, message_type, content)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (f"mm-{uuid.uuid4().hex[:10]}", meeting_id, speaker_id, msg_type, content),
                )

        self._emit("org.meeting.completed", summary, {"meeting_id": meeting_id})
        return self.get_meeting(meeting_id)

    def list_meetings(self) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT m.*, c.name AS called_by_name
                FROM org_meetings m
                LEFT JOIN org_employees c ON c.id = m.called_by_id
                ORDER BY m.created_at DESC LIMIT 12;
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_meeting(self, meeting_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            mtg = conn.execute(
                """
                SELECT m.*, c.name AS called_by_name
                FROM org_meetings m
                LEFT JOIN org_employees c ON c.id = m.called_by_id
                WHERE m.id = ?;
                """,
                (meeting_id,),
            ).fetchone()
            if mtg is None:
                raise ResourceNotFoundError(f"Meeting '{meeting_id}' not found")
            participants = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT p.*, e.name, e.role, e.department, e.employee_type
                    FROM org_meeting_participants p
                    JOIN org_employees e ON e.id = p.employee_id
                    WHERE p.meeting_id = ?
                    ORDER BY p.seat_index ASC;
                    """,
                    (meeting_id,),
                ).fetchall()
            ]
            messages = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT mm.*, e.name AS speaker_name, e.role AS speaker_role
                    FROM org_meeting_messages mm
                    JOIN org_employees e ON e.id = mm.speaker_id
                    WHERE mm.meeting_id = ?
                    ORDER BY mm.created_at ASC;
                    """,
                    (meeting_id,),
                ).fetchall()
            ]
        out = dict(mtg)
        out["participants"] = participants
        out["messages"] = messages
        return out
