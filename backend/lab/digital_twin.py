"""Permission-controlled Mac Digital Twin, 4-level Neural Graph, & Opt-In Activity Monitor."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import threading
import uuid
from typing import Any

from backend.security.boundaries import validate_project_path
from backend.core.events import EventBus
from backend.core.exceptions import ResourceNotFoundError, SecurityBoundaryError
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager


class MacDigitalTwinService:
    """Maintains an authorized, provenance-backed 4-level digital twin of the user's Mac."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.permission_manager = permission_manager
        self.event_bus = event_bus
        self._monitor_lock = threading.Lock()
        self._monitoring_state: str = "stopped"  # stopped | active | paused

    def _emit(self, event_type: str, summary: str, source_id: str | None = None, details: dict[str, Any] | None = None) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO mac_activity_events (id, source_id, event_type, summary, details_json, permission_level)
                VALUES (?, ?, ?, ?, ?, 1);
                """,
                (f"maev-{uuid.uuid4().hex[:12]}", source_id, event_type, summary, json.dumps(details or {})),
            )
        if self.event_bus:
            self.event_bus.emit(
                event_type=event_type,
                source_entity=source_id or "mac_digital_twin",
                target_entity="neural_core",
                metadata={"summary": summary, **(details or {})},
            )

    # --- Authorized Source Registration ---

    def register_source(
        self,
        source_type: str,
        name: str,
        path_or_identifier: str,
        exclude_patterns: list[str] | None = None,
    ) -> dict[str, Any]:
        if source_type == "directory":
            resolved = str(validate_project_path(path_or_identifier))
        else:
            resolved = path_or_identifier.strip()
            if not resolved:
                raise SecurityBoundaryError("Source identifier cannot be empty")

        self.permission_manager.check_and_audit(
            "register_mac_source",
            PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE,
            actor="human_director",
            details={"source_type": source_type, "path_or_identifier": resolved},
        )

        src_id = f"msrc-{uuid.uuid4().hex[:10]}"
        with self.db_manager.transaction() as conn:
            existing = conn.execute(
                "SELECT id FROM mac_sources WHERE path_or_identifier = ?;", (resolved,)
            ).fetchone()
            if existing:
                src_id = str(existing["id"])
                conn.execute(
                    """
                    UPDATE mac_sources
                    SET name = ?, status = 'authorized', exclude_patterns_json = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (name, json.dumps(exclude_patterns or []), src_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO mac_sources (id, source_type, name, path_or_identifier, status, exclude_patterns_json)
                    VALUES (?, ?, ?, ?, 'authorized', ?);
                    """,
                    (src_id, source_type, name, resolved, json.dumps(exclude_patterns or [])),
                )

        self._emit("mac_source_registered", f"Authorized {source_type} source: {name}", source_id=src_id)
        return self.get_source(src_id)

    def get_source(self, source_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM mac_sources WHERE id = ?;", (source_id,)).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Mac source '{source_id}' not found")
        d = dict(row)
        d["exclude_patterns"] = json.loads(d.pop("exclude_patterns_json", "[]"))
        return d

    def list_sources(self) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute("SELECT * FROM mac_sources ORDER BY created_at DESC;").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["exclude_patterns"] = json.loads(d.pop("exclude_patterns_json", "[]"))
            out.append(d)
        return out

    def update_source_status(self, source_id: str, status: str) -> dict[str, Any]:
        self.get_source(source_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                "UPDATE mac_sources SET status = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?;",
                (status, source_id),
            )
        self._emit("mac_source_updated", f"Source {source_id} -> {status}", source_id=source_id)
        return self.get_source(source_id)

    # --- Opt-In Activity Monitoring ---

    def set_monitoring_state(self, state: str) -> dict[str, Any]:
        with self._monitor_lock:
            self._monitoring_state = state
        self._emit("mac_monitoring_state", f"Mac opt-in activity monitoring -> {state}")
        return self.get_monitoring_status()

    def get_monitoring_status(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            events = conn.execute(
                "SELECT * FROM mac_activity_events ORDER BY created_at DESC LIMIT 30;"
            ).fetchall()
        parsed = []
        for e in events:
            d = dict(e)
            d["details"] = json.loads(d.pop("details_json", "{}"))
            parsed.append(d)
        return {
            "state": self._monitoring_state,
            "sources": self.list_sources(),
            "events": parsed,
        }

    # --- Safe Read-Only Mac Metadata Discovery ---

    def list_permitted_applications(self, limit: int = 25) -> list[dict[str, str]]:
        apps_dir = Path("/Applications")
        if not apps_dir.exists():
            return []
        items: list[dict[str, str]] = []
        try:
            for entry in sorted(apps_dir.iterdir()):
                if entry.suffix == ".app":
                    items.append({"name": entry.stem, "path": str(entry)})
                    if len(items) >= limit:
                        break
        except PermissionError:
            pass
        return items

    def list_permitted_processes(self, limit: int = 20) -> list[dict[str, Any]]:
        try:
            proc = subprocess.run(
                ["ps", "-eo", "pid,pcpu,pmem,comm"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            lines = [ln.strip() for ln in proc.stdout.splitlines()[1:] if ln.strip()]
            out: list[dict[str, Any]] = []
            for ln in lines[:limit]:
                parts = ln.split(None, 3)
                if len(parts) == 4:
                    out.append(
                        {
                            "pid": int(parts[0]),
                            "cpu_percent": float(parts[1]),
                            "mem_percent": float(parts[2]),
                            "command": os.path.basename(parts[3]),
                        }
                    )
            return out
        except Exception:
            return []

    # --- 4-Level Virtualized Digital Twin Graph Sync & Query ---

    def sync_digital_twin(self) -> dict[str, int]:
        """Populate digital_twin_entities and relationships from real authorized SQLite data."""
        self.permission_manager.check_and_audit(
            "sync_digital_twin",
            PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE,
            actor="digital_twin_service",
        )

        entities_upserted = 0
        rels_upserted = 0

        def upsert_entity(
            eid: str,
            etype: str,
            label: str,
            identifier: str,
            level: int,
            project_id: str | None = None,
            source_id: str | None = None,
            parent_id: str | None = None,
            meta: dict[str, Any] | None = None,
        ) -> None:
            nonlocal entities_upserted
            conn.execute(
                """
                INSERT INTO digital_twin_entities (
                    id, source_id, project_id, entity_type, label, identifier, parent_entity_id, level, metadata_json, last_observed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                ON CONFLICT(id) DO UPDATE SET
                    label = excluded.label,
                    identifier = excluded.identifier,
                    metadata_json = excluded.metadata_json,
                    last_observed_at = excluded.last_observed_at;
                """,
                (eid, source_id, project_id, etype, label, identifier, parent_id, level, json.dumps(meta or {})),
            )
            entities_upserted += 1

        def upsert_rel(src: str, tgt: str, rtype: str, provenance: str) -> None:
            nonlocal rels_upserted
            rid = f"dtrel-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{src}:{rtype}:{tgt}').hex[:12]}"
            conn.execute(
                """
                INSERT OR IGNORE INTO digital_twin_relationships (
                    id, source_entity_id, target_entity_id, relationship_type, provenance, weight
                )
                VALUES (?, ?, ?, ?, ?, 1.0);
                """,
                (rid, src, tgt, rtype, provenance),
            )
            rels_upserted += 1

        with self.db_manager.transaction() as conn:
            # Level 1 root resource
            upsert_entity("dt-mac-root", "resource", "Authorized Mac Workspace", os.uname().nodename, 1, meta={"arch": os.uname().machine})

            # Agents (Level 1 / 3)
            for ag in conn.execute("SELECT id, name, role, state, current_location_id FROM world_agents;").fetchall():
                eid = f"dt-{ag['id']}"
                upsert_entity(eid, "agent", ag["name"], ag["id"], 1, meta={"role": ag["role"], "state": ag["state"], "location": ag["current_location_id"]})
                upsert_rel("dt-mac-root", eid, "HOSTS_AGENT", "world_agents")

            # Authorized Projects -> Files (Level 3) -> Symbols (Level 4)
            for p in conn.execute("SELECT id, name, root_path, primary_language FROM projects;").fetchall():
                peid = f"dt-proj-{p['id']}"
                upsert_entity(peid, "project", p["name"], p["root_path"], 1, project_id=p["id"], parent_id="dt-mac-root", meta={"language": p["primary_language"]})
                upsert_rel("dt-mac-root", peid, "CONTAINS_PROJECT", "projects")

                for f in conn.execute("SELECT id, relative_path, language, size_bytes FROM files WHERE project_id = ? LIMIT 40;", (p["id"],)).fetchall():
                    feid = f"dt-file-{f['id']}"
                    upsert_entity(feid, "file", os.path.basename(f["relative_path"]), f["relative_path"], 3, project_id=p["id"], parent_id=peid, meta={"language": f["language"], "size_bytes": f["size_bytes"]})
                    upsert_rel(peid, feid, "CONTAINS_FILE", "files")

                    for s in conn.execute("SELECT id, name, symbol_type, start_line FROM code_symbols WHERE file_id = ? LIMIT 15;", (f["id"],)).fetchall():
                        seid = f"dt-sym-{s['id']}"
                        upsert_entity(seid, "symbol", s["name"], f"{f['relative_path']}:{s['start_line']}", 4, project_id=p["id"], parent_id=feid, meta={"symbol_type": s["symbol_type"]})
                        upsert_rel(feid, seid, "DEFINES_SYMBOL", "code_symbols")

            # Memories (Level 3)
            for m in conn.execute("SELECT id, project_id, title, category FROM memories LIMIT 40;").fetchall():
                meid = f"dt-mem-{m['id']}"
                upsert_entity(meid, "memory", m["title"], m["id"], 3, project_id=m["project_id"], meta={"category": m["category"]})
                if m["project_id"]:
                    upsert_rel(f"dt-proj-{m['project_id']}", meid, "HAS_MEMORY", "memories")

            # Tasks (Level 3)
            for t in conn.execute("SELECT id, objective_id, project_id, title, assigned_agent_id, status FROM agent_plan_tasks LIMIT 40;").fetchall():
                teid = f"dt-task-{t['id']}"
                upsert_entity(teid, "task", t["title"], t["id"], 3, project_id=t["project_id"], meta={"status": t["status"]})
                upsert_rel(f"dt-{t['assigned_agent_id']}", teid, "PERFORMS_TASK", "agent_plan_tasks")

            # Authorized Mac Sources (Level 2)
            for src in conn.execute("SELECT id, source_type, name, path_or_identifier, status FROM mac_sources WHERE status = 'authorized';").fetchall():
                seid = f"dt-src-{src['id']}"
                etype = "application" if src["source_type"] == "application" else "directory"
                upsert_entity(seid, etype, src["name"], src["path_or_identifier"], 2, source_id=src["id"], parent_id="dt-mac-root", meta={"source_type": src["source_type"]})
                upsert_rel("dt-mac-root", seid, "AUTHORIZED_SOURCE", "mac_sources")

        return {"entities": entities_upserted, "relationships": rels_upserted}

    def get_graph(
        self,
        max_level: int = 2,
        entity_type: str | None = None,
        search: str | None = None,
        focus_entity_id: str | None = None,
        limit: int = 120,
    ) -> dict[str, Any]:
        """Return virtualized, progressively loaded Digital Twin graph nodes and edges."""
        clauses: list[str] = ["level <= ?"]
        params: list[Any] = [max(1, min(4, int(max_level)))]
        if entity_type:
            clauses.append("entity_type = ?")
            params.append(entity_type)
        if search:
            clauses.append("(lower(label) LIKE ? OR lower(identifier) LIKE ?)")
            q = f"%{search.strip().lower()}%"
            params.extend([q, q])
        if focus_entity_id:
            clauses.append("(id = ? OR parent_entity_id = ?)")
            params.extend([focus_entity_id, focus_entity_id])

        params.append(min(250, max(1, int(limit))))
        where = " AND ".join(clauses)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM digital_twin_entities WHERE {where} ORDER BY level ASC, label ASC LIMIT ?;",
                tuple(params),
            ).fetchall()
            nodes = []
            node_ids: set[str] = set()
            for r in rows:
                d = dict(r)
                d["metadata"] = json.loads(d.pop("metadata_json", "{}"))
                nodes.append(d)
                node_ids.add(d["id"])

            edges: list[dict[str, Any]] = []
            if node_ids:
                placeholders = ",".join("?" for _ in node_ids)
                edge_rows = conn.execute(
                    f"""
                    SELECT * FROM digital_twin_relationships
                    WHERE source_entity_id IN ({placeholders}) AND target_entity_id IN ({placeholders})
                    LIMIT 400;
                    """,
                    tuple(node_ids) + tuple(node_ids),
                ).fetchall()
                edges = [dict(er) for er in edge_rows]

        return {"nodes": nodes, "edges": edges, "max_level": max_level}

    def get_entity_detail(self, entity_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM digital_twin_entities WHERE id = ?;", (entity_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Digital Twin entity '{entity_id}' not found")
            entity = dict(row)
            entity["metadata"] = json.loads(entity.pop("metadata_json", "{}"))
            parents = conn.execute(
                """
                SELECT r.relationship_type, r.provenance, e.id, e.label, e.entity_type
                FROM digital_twin_relationships r
                JOIN digital_twin_entities e ON e.id = r.source_entity_id
                WHERE r.target_entity_id = ?;
                """,
                (entity_id,),
            ).fetchall()
            children = conn.execute(
                """
                SELECT r.relationship_type, r.provenance, e.id, e.label, e.entity_type
                FROM digital_twin_relationships r
                JOIN digital_twin_entities e ON e.id = r.target_entity_id
                WHERE r.source_entity_id = ?;
                """,
                (entity_id,),
            ).fetchall()
        return {
            "entity": entity,
            "parents": [dict(p) for p in parents],
            "children": [dict(c) for c in children],
            "permitted_actions": ["focus_neighborhood", "expand_children", "inspect_provenance"],
        }
