"""Persistent, event-driven Multi-Agent World Simulation Engine."""

from __future__ import annotations

import json
import threading
import time
import uuid
from typing import Any

from backend.cognitive.engine import CognitiveIntelligenceEngine
from backend.core.events import EventBus
from backend.core.exceptions import NeuronError, ResourceNotFoundError
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.memory.service import MemoryEngine
from backend.reports.generator import TechnicalReportGenerator
from backend.search.retrieval import HybridRetrievalEngine
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager

DEFAULT_LOCATIONS: tuple[dict[str, Any], ...] = (
    {"id": "neural_core", "name": "Central Neural Core", "district_type": "core", "description": "Brain-inspired 3D network hub", "pos_x": 0.0, "pos_y": 0.0, "pos_z": 0.0, "accent_color": "#22d3ee"},
    {"id": "research_district", "name": "Research District", "district_type": "research", "description": "File discovery & doc search bay", "pos_x": -10.0, "pos_y": 0.0, "pos_z": -6.0, "accent_color": "#38bdf8"},
    {"id": "development_district", "name": "Development District", "district_type": "development", "description": "AST/Tree-sitter code analysis lab", "pos_x": 10.0, "pos_y": 0.0, "pos_z": -6.0, "accent_color": "#34d399"},
    {"id": "analysis_district", "name": "Analysis District", "district_type": "analysis", "description": "Evidence synthesis & pattern unit", "pos_x": 10.0, "pos_y": 0.0, "pos_z": 6.0, "accent_color": "#a78bfa"},
    {"id": "memory_library", "name": "Memory Library", "district_type": "memory", "description": "Persistent SQLite FTS5 memory vault", "pos_x": -10.0, "pos_y": 0.0, "pos_z": 6.0, "accent_color": "#f472b6"},
    {"id": "knowledge_graph_env", "name": "Knowledge Graph Environment", "district_type": "graph", "description": "Entity & relationship nexus", "pos_x": 0.0, "pos_y": 0.0, "pos_z": -12.0, "accent_color": "#818cf8"},
    {"id": "collaboration_center", "name": "Collaboration Center", "district_type": "collaboration", "description": "Multi-agent round-table hub", "pos_x": 0.0, "pos_y": 0.0, "pos_z": 10.0, "accent_color": "#fbbf24"},
    {"id": "agent_control_center", "name": "Agent Control Center", "district_type": "control", "description": "Coordinator & task dispatch deck", "pos_x": -5.5, "pos_y": 0.0, "pos_z": 11.0, "accent_color": "#2dd4bf"},
    {"id": "project_workspace", "name": "Project Workspace", "district_type": "workspace", "description": "Approved repository boundary deck", "pos_x": 5.5, "pos_y": 0.0, "pos_z": 11.0, "accent_color": "#60a5fa"},
    {"id": "report_center", "name": "Report & Results Center", "district_type": "reports", "description": "Technical reports & verification desk", "pos_x": 0.0, "pos_y": 0.0, "pos_z": 14.5, "accent_color": "#fb7185"},
    {"id": "exec_office", "name": "Executive Office — TUKARAM", "district_type": "executive", "description": "CEO & Founder executive command suite", "pos_x": 0.0, "pos_y": 0.0, "pos_z": -16.5, "accent_color": "#f59e0b"},
    {"id": "ops_bay", "name": "Operations Deck — YASH", "district_type": "management", "description": "Operations Manager coordination & approvals desk", "pos_x": -6.5, "pos_y": 0.0, "pos_z": -13.5, "accent_color": "#60a5fa"},
    {"id": "dev_bay_vaishu", "name": "Dev Workstation — VAISHU", "district_type": "development", "description": "Software Developer coding, terminal & debugging desk", "pos_x": 13.5, "pos_y": 0.0, "pos_z": -1.0, "accent_color": "#34d399"},
    {"id": "analytics_bay_shrushti", "name": "Analytics Desk — SHRUSHTI", "district_type": "analysis", "description": "Data & Business Analyst charts, metrics & reports desk", "pos_x": 13.5, "pos_y": 0.0, "pos_z": 10.5, "accent_color": "#f43f5e"},
    {"id": "recruitment_bay_harshal", "name": "Recruitment Desk — HARSHAL", "district_type": "recruitment", "description": "Hiring Recruiter pipeline & interview schedule desk", "pos_x": -13.5, "pos_y": 0.0, "pos_z": 0.0, "accent_color": "#38bdf8"},
)

DEFAULT_AGENTS: tuple[dict[str, Any], ...] = (
    {"id": "agent-orion", "name": "ORION", "role": "Coordinator", "description": "Receives objectives, decomposes work, and coordinates agents.", "avatar_color": "#22d3ee", "home_location_id": "agent_control_center"},
    {"id": "agent-atlas", "name": "ATLAS", "role": "Researcher", "description": "Searches indexed files, documentation, and collects evidence.", "avatar_color": "#38bdf8", "home_location_id": "research_district"},
    {"id": "agent-nova", "name": "NOVA", "role": "Developer", "description": "Examines source code, symbols, and dependency relationships.", "avatar_color": "#34d399", "home_location_id": "development_district"},
    {"id": "agent-echo", "name": "ECHO", "role": "Analyst", "description": "Synthesizes evidence, detects patterns, and prepares reports.", "avatar_color": "#a78bfa", "home_location_id": "analysis_district"},
    {"id": "agent-sage", "name": "SAGE", "role": "Memory Keeper", "description": "Retrieves persistent memories and checks staleness.", "avatar_color": "#f472b6", "home_location_id": "memory_library"},
    {"id": "agent-aegis", "name": "AEGIS", "role": "Reviewer", "description": "Verifies evidence and rejects unsupported claims.", "avatar_color": "#fbbf24", "home_location_id": "report_center"},
    {"id": "emp-tukaram", "name": "TUKARAM", "role": "CEO & Founder", "description": "CEO & Founder overseeing the complete NEURON organization.", "avatar_color": "#f59e0b", "home_location_id": "exec_office"},
    {"id": "emp-yash", "name": "YASH", "role": "Operations Manager", "description": "Operations Manager coordinating team assignments, deadlines, and reports.", "avatar_color": "#60a5fa", "home_location_id": "ops_bay"},
    {"id": "emp-vaishu", "name": "VAISHU", "role": "Developer", "description": "Software Developer writing code, debugging, and running tests.", "avatar_color": "#34d399", "home_location_id": "dev_bay_vaishu"},
    {"id": "emp-shrushti", "name": "SHRUSHTI", "role": "Analyst", "description": "Data and Business Analyst inspecting datasets, charts, and reports.", "avatar_color": "#f43f5e", "home_location_id": "analytics_bay_shrushti"},
    {"id": "emp-harshal", "name": "HARSHAL", "role": "Hiring Recruiter", "description": "Hiring Recruiter managing authorized candidate pipelines and schedules.", "avatar_color": "#38bdf8", "home_location_id": "recruitment_bay_harshal"},
)


class WorldSimulationEngine:
    """Manages persistent 3D world locations, 6 agents, tasks, conversations, and events."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        project_manager: ProjectManager,
        indexing_pipeline: IndexingPipeline,
        memory_engine: MemoryEngine,
        retrieval_engine: HybridRetrievalEngine,
        cognitive_engine: CognitiveIntelligenceEngine,
        report_generator: TechnicalReportGenerator,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.project_manager = project_manager
        self.indexing_pipeline = indexing_pipeline
        self.memory_engine = memory_engine
        self.retrieval_engine = retrieval_engine
        self.cognitive_engine = cognitive_engine
        self.report_generator = report_generator
        self.permission_manager = permission_manager
        self.event_bus = event_bus
        self._cancel_lock = threading.Lock()
        self._cancelled_tasks: set[str] = set()
        self.seed_world()

    def seed_world(self) -> None:
        """Idempotently seed the 10 world locations, 6 agents, and agent relationships."""
        with self.db_manager.transaction() as conn:
            for loc in DEFAULT_LOCATIONS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO world_locations (
                        id, name, district_type, description, pos_x, pos_y, pos_z, accent_color
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        loc["id"], loc["name"], loc["district_type"], loc["description"],
                        loc["pos_x"], loc["pos_y"], loc["pos_z"], loc["accent_color"],
                    ),
                )
            for ag in DEFAULT_AGENTS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO world_agents (
                        id, name, role, description, avatar_color, home_location_id, current_location_id, state, status_message
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'Idle', 'Standing by');
                    """,
                    (
                        ag["id"], ag["name"], ag["role"], ag["description"],
                        ag["avatar_color"], ag["home_location_id"], ag["home_location_id"],
                    ),
                )
            for target in ("agent-atlas", "agent-nova", "agent-echo", "agent-sage", "agent-aegis"):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO world_agent_relationships (id, source_agent_id, target_agent_id, relationship_type, strength)
                    VALUES (?, 'agent-orion', ?, 'COORDINATES', 1.0);
                    """,
                    (f"rel-orion-{target}", target),
                )

    def _emit_world_event(
        self,
        event_type: str,
        summary: str,
        region: str = "neural_core",
        agent_id: str | None = None,
        task_id: str | None = None,
        project_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO world_events (id, event_type, agent_id, task_id, project_id, region, summary, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    event_type,
                    agent_id,
                    task_id,
                    project_id,
                    region,
                    summary,
                    json.dumps(payload or {}),
                ),
            )
        if self.event_bus:
            self.event_bus.emit(
                event_type=event_type,
                project_id=project_id,
                source_entity=agent_id,
                target_entity=task_id,
                metadata={"region": region, "summary": summary, **(payload or {})},
            )

    def _update_agent(
        self,
        agent_id: str,
        state: str,
        location_id: str,
        status_message: str,
        task_id: str | None = None,
        objective: str = "",
        project_id: str | None = None,
    ) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE world_agents
                SET state = ?, current_location_id = ?, status_message = ?,
                    current_task_id = ?, objective = ?, project_id = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (state, location_id, status_message, task_id, objective, project_id, agent_id),
            )

    def _post_message(
        self,
        conversation_id: str,
        task_id: str,
        sender_id: str,
        receiver_id: str | None,
        content: str,
        message_type: str = "coordination",
        evidence_refs: list[str] | None = None,
    ) -> dict[str, Any]:
        msg_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO world_messages (
                    id, conversation_id, task_id, sender_id, receiver_id,
                    message_content, message_type, evidence_refs_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    msg_id,
                    conversation_id,
                    task_id,
                    sender_id,
                    receiver_id,
                    content,
                    message_type,
                    json.dumps(evidence_refs or []),
                ),
            )
        self._emit_world_event(
            "message_sent",
            f"{sender_id} -> {receiver_id or 'group'}: {content[:70]}",
            region="collaboration",
            agent_id=sender_id,
            task_id=task_id,
            payload={"receiver_id": receiver_id, "message_id": msg_id},
        )
        return {"id": msg_id, "sender_id": sender_id, "receiver_id": receiver_id, "content": content}

    def get_settings(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM world_simulation_settings WHERE id = 1;").fetchone()
            return dict(row)

    def update_settings(
        self,
        simulation_speed: float | None = None,
        quality_preset: str | None = None,
        effects_enabled: bool | None = None,
    ) -> dict[str, Any]:
        curr = self.get_settings()
        spd = simulation_speed if simulation_speed is not None else curr["simulation_speed"]
        qual = (
            quality_preset
            if quality_preset in {"low", "balanced", "medium", "high", "cinematic"}
            else curr["quality_preset"]
        )
        eff = (1 if effects_enabled else 0) if effects_enabled is not None else curr["effects_enabled"]
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE world_simulation_settings
                SET simulation_speed = ?, quality_preset = ?, effects_enabled = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = 1;
                """,
                (max(0.25, min(3.0, spd)), qual, eff),
            )
        return self.get_settings()

    def pause_simulation(self) -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            conn.execute("UPDATE world_simulation_settings SET is_paused = 1 WHERE id = 1;")
        self._emit_world_event("simulation_paused", "World simulation paused")
        return self.get_settings()

    def resume_simulation(self) -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            conn.execute("UPDATE world_simulation_settings SET is_paused = 0 WHERE id = 1;")
        self._emit_world_event("simulation_resumed", "World simulation resumed")
        return self.get_settings()

    def reset_simulation(self) -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE world_agents
                SET state = 'Idle', current_location_id = home_location_id,
                    current_task_id = NULL, objective = '', status_message = 'Standing by',
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now');
                """
            )
        self._emit_world_event("simulation_reset", "All agents returned to home workstations")
        return self.get_world_state()

    def cancel_task(self, task_id: str) -> dict[str, Any]:
        with self._cancel_lock:
            self._cancelled_tasks.add(task_id)
        with self.db_manager.transaction() as conn:
            row = conn.execute("SELECT id FROM world_tasks WHERE id = ?;", (task_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"World task '{task_id}' not found.")
            conn.execute(
                """
                UPDATE world_tasks
                SET status = 'cancelled', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ? AND status IN ('queued', 'running');
                """,
                (task_id,),
            )
        return self.get_task(task_id)

    def assign_task(
        self,
        objective: str,
        project_id: str | None = None,
        sync: bool = True,
    ) -> dict[str, Any]:
        """Assign a real objective to the multi-agent society backed by NEURON services."""
        sim_settings = self.get_settings()
        if sim_settings["is_paused"]:
            raise NeuronError(
                "Simulation is currently paused. Resume simulation before assigning tasks.",
                code="SIMULATION_PAUSED",
                status_code=409,
            )

        if project_id:
            self.project_manager.get_project(project_id)

        self.permission_manager.check_and_audit(
            "assign_world_agent_task",
            PermissionLevel.LEVEL_1_READ_ONLY,
            project_id=project_id,
            details={"objective": objective[:200]},
        )

        task_id = str(uuid.uuid4())
        conv_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO world_tasks (id, project_id, objective, status, progress)
                VALUES (?, ?, ?, 'queued', 0);
                """,
                (task_id, project_id, objective.strip()),
            )
            conn.execute(
                """
                INSERT INTO world_conversations (id, task_id, project_id, title, conversation_type)
                VALUES (?, ?, ?, ?, 'meeting');
                """,
                (conv_id, task_id, project_id, f"Task: {objective.strip()[:80]}"),
            )

        self._emit_world_event(
            "task_assigned",
            f"ORION received objective: {objective.strip()[:80]}",
            region="control",
            agent_id="agent-orion",
            task_id=task_id,
            project_id=project_id,
        )

        if sync:
            self._execute_task(task_id, conv_id, objective.strip(), project_id)
        else:
            threading.Thread(
                target=self._execute_task,
                args=(task_id, conv_id, objective.strip(), project_id),
                daemon=True,
            ).start()

        return self.get_task(task_id)

    def _execute_task(
        self,
        task_id: str,
        conv_id: str,
        objective: str,
        project_id: str | None,
    ) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                "UPDATE world_tasks SET status = 'running', progress = 10 WHERE id = ?;",
                (task_id,),
            )

        try:
            # 1. ORION -> Collaboration Center
            self._update_agent("agent-orion", "Thinking", "collaboration_center", "Decomposing objective", task_id, objective, project_id)
            self._post_message(conv_id, task_id, "agent-orion", None, f"Objective received: {objective}. Dispatching ATLAS, NOVA, SAGE, ECHO, and AEGIS.")
            self._emit_world_event("collaboration_started", "Agents gathering for task coordination", region="collaboration", agent_id="agent-orion", task_id=task_id, project_id=project_id)

            # 2. ATLAS -> Research District (real file search using intent target components)
            self._update_agent("agent-atlas", "Researching", "research_district", "Searching indexed files", task_id, objective, project_id)
            intent = self.cognitive_engine.classify_task_intent(objective, project_id=project_id)
            search_terms = intent.target_components[:3] or [objective]
            seen_hits: dict[str, dict[str, Any]] = {}
            for term in search_terms:
                for hit in self.indexing_pipeline.search_files(term, project_id=project_id, limit=6):
                    seen_hits[hit["id"]] = hit
            file_hits = list(seen_hits.values())[:8]
            file_paths = [f["relative_path"] for f in file_hits]
            self._post_message(
                conv_id, task_id, "agent-atlas", "agent-orion",
                f"Found {len(file_hits)} relevant indexed file(s): {', '.join(file_paths[:5]) or 'none matched'}.",
                message_type="research_findings",
                evidence_refs=file_paths,
            )
            self._emit_world_event("knowledge_retrieved", f"ATLAS retrieved {len(file_hits)} files", region="indexing", agent_id="agent-atlas", task_id=task_id, project_id=project_id)

            # 3. NOVA -> Development District (real cognitive context)
            self._update_agent("agent-nova", "Working", "development_district", "Analyzing code symbols & dependencies", task_id, objective, project_id)
            ctx = self.cognitive_engine.prepare_task_context(objective, project_id=project_id, context_budget=3000)
            resolved_pid = ctx.get("project_id") or project_id
            sym_names = [s["name"] for s in ctx.get("relevant_symbols", [])[:5]]
            self._post_message(
                conv_id, task_id, "agent-nova", "agent-orion",
                f"Classified intent as '{ctx['intent']['category']}'. Symbols: {', '.join(sym_names) or 'none'}. Dependencies: {', '.join(ctx.get('dependencies', [])[:5]) or 'none'}.",
                message_type="code_analysis",
                evidence_refs=[r["path"] for r in ctx.get("source_references", [])[:8]],
            )
            self._emit_world_event("context_prepared", f"NOVA prepared context ({ctx['estimated_token_count']} est. tokens)", region="reasoning", agent_id="agent-nova", task_id=task_id, project_id=resolved_pid)

            # 4. SAGE -> Memory Library (real memory search)
            self._update_agent("agent-sage", "Researching", "memory_library", "Querying persistent memories", task_id, objective, project_id)
            mems = self.retrieval_engine.search_memory(objective, project_id=resolved_pid, limit=5)
            self._post_message(
                conv_id, task_id, "agent-sage", "agent-echo",
                f"Retrieved {len(mems)} persistent memory record(s) and {len(ctx.get('decisions', []))} decision(s).",
                message_type="memory_report",
            )
            self._emit_world_event("memory_retrieved", f"SAGE retrieved {len(mems)} memories", region="memory", agent_id="agent-sage", task_id=task_id, project_id=resolved_pid)

            # 5. ECHO -> Analysis District
            self._update_agent("agent-echo", "Working", "analysis_district", "Synthesizing evidence", task_id, objective, project_id)
            self._post_message(
                conv_id, task_id, "agent-echo", "agent-aegis",
                f"Synthesized {len(ctx.get('relevant_files', []))} files, {len(mems)} memories, and {len(ctx.get('known_issues', []))} open issues for review.",
                message_type="analysis_summary",
            )

            # 6. AEGIS -> Collaboration Center (evidence review)
            self._update_agent("agent-aegis", "Reviewing", "collaboration_center", "Verifying source evidence", task_id, objective, project_id)
            missing = ctx.get("missing_information", [])
            review_note = (
                f"Verified {len(ctx.get('source_references', []))} source reference(s)."
                if not missing
                else f"Review completed with warnings: {'; '.join(missing)}"
            )
            self._post_message(conv_id, task_id, "agent-aegis", "agent-orion", review_note, message_type="review")
            self._emit_world_event("review_completed", review_note, region="output", agent_id="agent-aegis", task_id=task_id, project_id=resolved_pid)

            # 7. Complete
            summary = f"Completed '{objective[:60]}' ({ctx['intent']['category']}, {len(ctx.get('relevant_files', []))} files, ~{ctx['estimated_token_count']} tokens)."
            evidence = list(dict.fromkeys(file_paths + [r["path"] for r in ctx.get("source_references", [])]))[:15]
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE world_tasks
                    SET status = 'completed', progress = 100, result_summary = ?,
                        evidence_json = ?, completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (summary, json.dumps(evidence), task_id),
                )

            for ag in DEFAULT_AGENTS:
                self._update_agent(ag["id"], "Completed", ag["home_location_id"], "Task completed", task_id, objective, resolved_pid)
            self._emit_world_event("task_completed", summary, region="neural_core", agent_id="agent-orion", task_id=task_id, project_id=resolved_pid)

        except Exception as exc:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE world_tasks SET status = 'failed', result_summary = ? WHERE id = ?;",
                    (str(exc), task_id),
                )
            self._update_agent("agent-orion", "Failed", "agent_control_center", str(exc), task_id, objective, project_id)
            self._emit_world_event("task_failed", str(exc), region="neural_core", agent_id="agent-orion", task_id=task_id, project_id=project_id)

    def get_world_state(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            locations = [dict(r) for r in conn.execute("SELECT * FROM world_locations;").fetchall()]
            agents = [dict(r) for r in conn.execute("SELECT * FROM world_agents ORDER BY name ASC;").fetchall()]
            relationships = [dict(r) for r in conn.execute("SELECT * FROM world_agent_relationships;").fetchall()]
            tasks = [dict(r) for r in conn.execute("SELECT * FROM world_tasks ORDER BY created_at DESC LIMIT 20;").fetchall()]
            settings = dict(conn.execute("SELECT * FROM world_simulation_settings WHERE id = 1;").fetchone())
        return {
            "locations": locations,
            "agents": agents,
            "relationships": relationships,
            "recent_tasks": tasks,
            "settings": settings,
        }

    def list_agents(self) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM world_agents ORDER BY name ASC;").fetchall()]

    def get_agent(self, agent_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM world_agents WHERE id = ? OR name = ?;", (agent_id, agent_id)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Agent '{agent_id}' not found.")
            msgs = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM world_messages WHERE sender_id = ? OR receiver_id = ? ORDER BY created_at DESC LIMIT 30;",
                    (row["id"], row["id"]),
                ).fetchall()
            ]
        d = dict(row)
        d["recent_messages"] = msgs
        return d

    def get_task(self, task_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM world_tasks WHERE id = ?;", (task_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"World task '{task_id}' not found.")
            msgs = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM world_messages WHERE task_id = ? ORDER BY created_at ASC;",
                    (task_id,),
                ).fetchall()
            ]
        d = dict(row)
        d["evidence"] = json.loads(d.pop("evidence_json", "[]"))
        d["messages"] = msgs
        return d

    def list_tasks(self, limit: int = 30) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute("SELECT * FROM world_tasks ORDER BY created_at DESC LIMIT ?;", (limit,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["evidence"] = json.loads(d.pop("evidence_json", "[]"))
            out.append(d)
        return out

    def list_messages(self, task_id: str | None = None, limit: int = 60) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if task_id:
                rows = conn.execute(
                    "SELECT * FROM world_messages WHERE task_id = ? ORDER BY created_at ASC LIMIT ?;",
                    (task_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM world_messages ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        return [dict(r) for r in rows]

    def list_events(self, limit: int = 60) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute("SELECT * FROM world_events ORDER BY created_at DESC LIMIT ?;", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def get_neural_activity(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT region, COUNT(*) AS cnt, MAX(created_at) AS last_at FROM world_events GROUP BY region;"
            ).fetchall()
            recent = [dict(r) for r in conn.execute("SELECT * FROM world_events ORDER BY created_at DESC LIMIT 20;").fetchall()]
        return {
            "regions": {r["region"]: {"count": int(r["cnt"]), "last_at": r["last_at"]} for r in rows},
            "recent_pulses": recent,
            "scientific_note": "Brain-inspired visualization of NEURON's actual system & agent events (not biological or LLM hidden activations).",
        }

    def get_world_health(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            agents_active = conn.execute("SELECT COUNT(*) AS c FROM world_agents WHERE state != 'Idle';").fetchone()["c"]
            tasks_total = conn.execute("SELECT COUNT(*) AS c FROM world_tasks;").fetchone()["c"]
            msgs_total = conn.execute("SELECT COUNT(*) AS c FROM world_messages;").fetchone()["c"]
        settings = self.get_settings()
        return {
            "simulation_paused": bool(settings["is_paused"]),
            "quality_preset": settings["quality_preset"],
            "active_agents": int(agents_active),
            "total_tasks": int(tasks_total),
            "total_messages": int(msgs_total),
        }

    def pause_agent(self, agent_id: str) -> dict[str, Any]:
        self.permission_manager.check_and_audit(
            "world_agent_pause",
            PermissionLevel.LEVEL_1_READ_ONLY,
            details={"agent_id": agent_id},
        )
        ag = self.get_agent(agent_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE world_agents
                SET is_paused = 1, state = 'Waiting', status_message = 'Agent paused by user',
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (ag["id"],),
            )
        self._emit_world_event("agent_paused", f"{ag['name']} paused by user", agent_id=ag["id"])
        return self.get_agent(ag["id"])

    def resume_agent(self, agent_id: str) -> dict[str, Any]:
        self.permission_manager.check_and_audit(
            "world_agent_resume",
            PermissionLevel.LEVEL_1_READ_ONLY,
            details={"agent_id": agent_id},
        )
        ag = self.get_agent(agent_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE world_agents
                SET is_paused = 0, state = 'Idle', status_message = 'Standing by',
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (ag["id"],),
            )
        self._emit_world_event("agent_resumed", f"{ag['name']} resumed", agent_id=ag["id"])
        return self.get_agent(ag["id"])

    def command_agent(
        self,
        agent_id: str,
        *,
        action: str,
        location_id: str | None = None,
        objective: str | None = None,
        project_id: str | None = None,
    ) -> dict[str, Any]:
        self.permission_manager.check_and_audit(
            "world_agent_command",
            PermissionLevel.LEVEL_1_READ_ONLY,
            project_id=project_id,
            details={"agent_id": agent_id, "action": action, "location_id": location_id},
        )
        sim_settings = self.get_settings()
        if sim_settings["is_paused"]:
            raise NeuronError("Simulation is paused. Resume before commanding agents.", code="SIMULATION_PAUSED", status_code=409)

        ag = self.get_agent(agent_id)
        if ag.get("is_paused"):
            raise NeuronError(f"Agent '{ag['name']}' is paused. Resume agent first.", code="AGENT_PAUSED", status_code=409)

        if action == "move":
            if not location_id:
                raise NeuronError("location_id is required for 'move' command.", code="VALIDATION_ERROR", status_code=422)
            with self.db_manager.connection() as conn:
                loc = conn.execute("SELECT id, name FROM world_locations WHERE id = ?;", (location_id,)).fetchone()
            if not loc:
                raise ResourceNotFoundError(f"Location '{location_id}' not found.")
            self._update_agent(ag["id"], "Idle", location_id, f"Moved to {loc['name']}", project_id=project_id)
            self._emit_world_event("agent_moved", f"{ag['name']} moved to {loc['name']}", agent_id=ag["id"], project_id=project_id)
            return self.get_agent(ag["id"])

        if action == "return_home":
            self._update_agent(ag["id"], "Idle", ag["home_location_id"], "Standing by at workstation")
            self._emit_world_event("agent_returned", f"{ag['name']} returned to home workstation", agent_id=ag["id"])
            return self.get_agent(ag["id"])

        if action == "interact":
            target_loc = location_id or ag["current_location_id"]
            with self.db_manager.connection() as conn:
                loc = conn.execute("SELECT id, name FROM world_locations WHERE id = ?;", (target_loc,)).fetchone()
            if not loc:
                raise ResourceNotFoundError(f"Location '{target_loc}' not found.")
            next_state = "Reviewing" if ag["name"] == "AEGIS" else "Working"
            self._update_agent(ag["id"], next_state, target_loc, f"Interacting at {loc['name']}", project_id=project_id)
            self._emit_world_event("agent_interacted", f"{ag['name']} inspected {loc['name']}", agent_id=ag["id"], project_id=project_id)
            return self.get_agent(ag["id"])

        if action == "assign_task":
            clean_obj = (objective or "").strip()
            if not clean_obj:
                raise NeuronError("objective is required for 'assign_task' command.", code="VALIDATION_ERROR", status_code=422)
            if project_id:
                self.project_manager.get_project(project_id)
            task_id = str(uuid.uuid4())
            conv_id = str(uuid.uuid4())
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "INSERT INTO world_tasks (id, project_id, objective, status, progress) VALUES (?, ?, ?, 'running', 15);",
                    (task_id, project_id, clean_obj),
                )
                conn.execute(
                    "INSERT INTO world_conversations (id, task_id, project_id, title, conversation_type) VALUES (?, ?, ?, ?, 'direct');",
                    (conv_id, task_id, project_id, f"{ag['name']}: {clean_obj[:60]}"),
                )
            try:
                if ag["name"] == "ATLAS":
                    self._update_agent(ag["id"], "Researching", "research_district", f"Searching: {clean_obj[:48]}", task_id, clean_obj, project_id)
                    hits = self.indexing_pipeline.search_files(clean_obj, project_id=project_id, limit=6)
                    summary = f"ATLAS found {len(hits)} indexed file(s)."
                elif ag["name"] == "SAGE":
                    self._update_agent(ag["id"], "Researching", "memory_library", f"Querying memories: {clean_obj[:40]}", task_id, clean_obj, project_id)
                    mems = self.retrieval_engine.search_memory(clean_obj, project_id=project_id, limit=5)
                    summary = f"SAGE retrieved {len(mems)} memory record(s)."
                elif ag["name"] == "AEGIS":
                    self._update_agent(ag["id"], "Reviewing", "report_center", f"Security audit: {clean_obj[:44]}", task_id, clean_obj, project_id)
                    ctx = self.cognitive_engine.prepare_task_context(clean_obj, project_id=project_id, context_budget=1500)
                    summary = f"AEGIS verified {len(ctx.get('source_references', []))} reference(s)."
                else:
                    self._update_agent(ag["id"], "Working", ag["home_location_id"], f"Executing: {clean_obj[:44]}", task_id, clean_obj, project_id)
                    ctx = self.cognitive_engine.prepare_task_context(clean_obj, project_id=project_id, context_budget=2000)
                    summary = f"{ag['name']} analyzed {len(ctx.get('relevant_files', []))} files (~{ctx.get('estimated_token_count', 0)} tokens)."

                self._post_message(conv_id, task_id, ag["id"], None, summary, message_type="task_result")
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        "UPDATE world_tasks SET status = 'completed', progress = 100, result_summary = ?, completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?;",
                        (summary, task_id),
                    )
                self._update_agent(ag["id"], "Completed", ag["home_location_id"], summary[:120], task_id, clean_obj, project_id)
                self._emit_world_event("agent_task_completed", summary, agent_id=ag["id"], task_id=task_id, project_id=project_id)
                return self.get_agent(ag["id"])
            except Exception as exc:
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        "UPDATE world_tasks SET status = 'failed', result_summary = ? WHERE id = ?;",
                        (str(exc), task_id),
                    )
                self._update_agent(ag["id"], "Failed", ag["home_location_id"], str(exc)[:120], task_id, clean_obj, project_id)
                self._emit_world_event("agent_task_failed", str(exc), agent_id=ag["id"], task_id=task_id, project_id=project_id)
                return self.get_agent(ag["id"])

        raise NeuronError(f"Unsupported agent command '{action}'.", code="VALIDATION_ERROR", status_code=422)
