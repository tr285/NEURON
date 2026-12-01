"""SQLite-backed Knowledge Graph Engine for NEURON."""

from __future__ import annotations

import json
import uuid
from collections import deque
from typing import Any, Literal

from backend.core.exceptions import ResourceNotFoundError
from database.connection import DatabaseManager

EntityType = Literal[
    "Project",
    "Directory",
    "File",
    "Class",
    "Function",
    "Module",
    "Dependency",
    "Decision",
    "Error",
    "Solution",
    "Memory",
    "Report",
]

RelationshipType = Literal[
    "CONTAINS",
    "IMPORTS",
    "DEPENDS_ON",
    "CALLS",
    "REFERENCES",
    "IMPLEMENTS",
    "RELATED_TO",
    "DECIDED_BY",
    "AFFECTS",
    "SOLVES",
    "SUPERSEDES",
    "BELONGS_TO",
]


class KnowledgeGraphEngine:
    """Deterministic, evidence-backed knowledge graph stored in SQLite."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def upsert_node(
        self,
        name: str,
        entity_type: str,
        project_id: str | None = None,
        canonical_key: str | None = None,
        description: str = "",
        source_ref: str = "",
        properties: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create or update a graph node deterministically."""
        key = canonical_key or f"{project_id or 'global'}:{entity_type}:{name}"
        props_json = json.dumps(properties or {})

        with self.db_manager.transaction() as conn:
            existing = conn.execute(
                "SELECT id FROM knowledge_entities WHERE canonical_key = ?;",
                (key,),
            ).fetchone()
            if existing:
                node_id = existing["id"]
                conn.execute(
                    """
                    UPDATE knowledge_entities
                    SET name = ?, description = ?, source_ref = ?, properties_json = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (name, description, source_ref, props_json, node_id),
                )
            else:
                node_id = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO knowledge_entities (
                        id, project_id, name, entity_type, description,
                        properties_json, canonical_key, source_ref
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (node_id, project_id, name, entity_type, description, props_json, key, source_ref),
                )
        return self.get_node(node_id)

    def upsert_edge(
        self,
        source_entity_id: str,
        target_entity_id: str,
        relationship_type: str,
        source_evidence: str,
        confidence: float = 1.0,
        verification_status: Literal["verified", "inferred", "unverified"] = "verified",
        weight: float = 1.0,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create or update an evidence-backed relationship between two nodes."""
        meta_json = json.dumps(metadata or {})
        with self.db_manager.transaction() as conn:
            src = conn.execute(
                "SELECT id, project_id FROM knowledge_entities WHERE id = ?;", (source_entity_id,)
            ).fetchone()
            tgt = conn.execute(
                "SELECT id, project_id FROM knowledge_entities WHERE id = ?;", (target_entity_id,)
            ).fetchone()
            if not src or not tgt:
                raise ResourceNotFoundError("Source or target knowledge entity not found.")

            existing = conn.execute(
                """
                SELECT id FROM knowledge_relationships
                WHERE source_entity_id = ? AND target_entity_id = ? AND relationship_type = ?;
                """,
                (source_entity_id, target_entity_id, relationship_type),
            ).fetchone()

            if existing:
                edge_id = existing["id"]
                conn.execute(
                    """
                    UPDATE knowledge_relationships
                    SET weight = ?, metadata_json = ?, source_evidence = ?,
                        confidence = ?, verification_status = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (weight, meta_json, source_evidence, confidence, verification_status, edge_id),
                )
            else:
                edge_id = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO knowledge_relationships (
                        id, source_entity_id, target_entity_id, relationship_type,
                        weight, metadata_json, source_evidence, confidence, verification_status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        edge_id,
                        source_entity_id,
                        target_entity_id,
                        relationship_type,
                        weight,
                        meta_json,
                        source_evidence,
                        confidence,
                        verification_status,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                    VALUES (?, ?, 'relationship_created', 'system', ?, ?);
                    """,
                    (
                        str(uuid.uuid4()),
                        src["project_id"],
                        f"Linked {relationship_type} ({source_evidence[:60]})",
                        json.dumps({"edge_id": edge_id, "relationship_type": relationship_type}),
                    ),
                )

            row = conn.execute("SELECT * FROM knowledge_relationships WHERE id = ?;", (edge_id,)).fetchone()
            return self._edge_to_dict(row)

    def delete_edge(self, edge_id: str) -> None:
        """Delete a knowledge graph relationship and log the event."""
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                """
                SELECT kr.*, ke.project_id
                FROM knowledge_relationships kr
                JOIN knowledge_entities ke ON ke.id = kr.source_entity_id
                WHERE kr.id = ?;
                """,
                (edge_id,),
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Relationship '{edge_id}' not found.")
            conn.execute("DELETE FROM knowledge_relationships WHERE id = ?;", (edge_id,))
            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'relationship_removed', 'user', ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    row["project_id"],
                    f"Removed relationship {row['relationship_type']}",
                    json.dumps({"edge_id": edge_id}),
                ),
            )

    def sync_project_graph(self, project_id: str) -> dict[str, int]:
        """Synchronize graph nodes and edges from real indexed SQLite records."""
        with self.db_manager.connection() as conn:
            proj = conn.execute("SELECT * FROM projects WHERE id = ?;", (project_id,)).fetchone()
            if not proj:
                raise ResourceNotFoundError(f"Project '{project_id}' not found.")
            files = conn.execute("SELECT * FROM files WHERE project_id = ?;", (project_id,)).fetchall()
            symbols = conn.execute(
                "SELECT * FROM code_symbols WHERE project_id = ? AND symbol_type IN ('class', 'function', 'interface') LIMIT 400;",
                (project_id,),
            ).fetchall()
            imports = conn.execute(
                "SELECT * FROM file_imports WHERE project_id = ? LIMIT 400;",
                (project_id,),
            ).fetchall()
            decisions = conn.execute(
                "SELECT * FROM decisions WHERE project_id = ?;",
                (project_id,),
            ).fetchall()
            issues = conn.execute(
                "SELECT * FROM issue_records WHERE project_id = ?;",
                (project_id,),
            ).fetchall()

        proj_node = self.upsert_node(
            name=proj["name"],
            entity_type="Project",
            project_id=project_id,
            canonical_key=f"project:{project_id}",
            description=proj["description"] or proj["root_path"],
            source_ref=proj["root_path"],
            properties={"primary_language": proj["primary_language"]},
        )

        file_nodes_by_id: dict[str, str] = {}
        nodes_created = 1
        edges_created = 0

        for f in files:
            f_node = self.upsert_node(
                name=f["relative_path"],
                entity_type="File",
                project_id=project_id,
                canonical_key=f"file:{f['id']}",
                description=f["summary"] or f["relative_path"],
                source_ref=f["relative_path"],
                properties={"language": f["language"], "size_bytes": f["size_bytes"]},
            )
            file_nodes_by_id[f["id"]] = f_node["id"]
            nodes_created += 1
            self.upsert_edge(
                proj_node["id"],
                f_node["id"],
                "CONTAINS",
                source_evidence=f"Indexed file {f['relative_path']} in project",
            )
            edges_created += 1

        for s in symbols:
            f_node_id = file_nodes_by_id.get(s["file_id"])
            if not f_node_id:
                continue
            etype = "Class" if s["symbol_type"] in {"class", "interface"} else "Function"
            s_node = self.upsert_node(
                name=s["qualified_name"],
                entity_type=etype,
                project_id=project_id,
                canonical_key=f"symbol:{s['id']}",
                description=s["signature"] or s["qualified_name"],
                source_ref=f"L{s['start_line']}-{s['end_line']}",
            )
            nodes_created += 1
            self.upsert_edge(
                f_node_id,
                s_node["id"],
                "CONTAINS",
                source_evidence=f"AST/Tree-sitter symbol at L{s['start_line']}",
            )
            edges_created += 1

        for imp in imports:
            f_node_id = file_nodes_by_id.get(imp["file_id"])
            if not f_node_id:
                continue
            mod_node = self.upsert_node(
                name=imp["module_name"],
                entity_type="Module",
                project_id=project_id,
                canonical_key=f"module:{project_id}:{imp['module_name']}",
                description=f"Imported module {imp['module_name']}",
                source_ref=f"L{imp['line_number']}",
            )
            nodes_created += 1
            self.upsert_edge(
                f_node_id,
                mod_node["id"],
                "IMPORTS",
                source_evidence=f"Import statement at line {imp['line_number']}",
            )
            edges_created += 1

        for dec in decisions:
            d_node = self.upsert_node(
                name=dec["title"],
                entity_type="Decision",
                project_id=project_id,
                canonical_key=f"decision:{dec['id']}",
                description=dec["decision"][:300],
                source_ref=dec["status"],
            )
            nodes_created += 1
            self.upsert_edge(
                d_node["id"],
                proj_node["id"],
                "BELONGS_TO",
                source_evidence="Architecture Decision Record",
            )
            edges_created += 1

        for iss in issues:
            e_node = self.upsert_node(
                name=iss["title"],
                entity_type="Error",
                project_id=project_id,
                canonical_key=f"issue:{iss['id']}",
                description=iss["description"][:300],
                source_ref=iss["verification_status"],
            )
            nodes_created += 1
            self.upsert_edge(
                e_node["id"],
                proj_node["id"],
                "AFFECTS",
                source_evidence=iss["source_evidence"] or "Issue record",
            )
            edges_created += 1
            if iss["solution"]:
                sol_node = self.upsert_node(
                    name=f"Solution: {iss['title']}",
                    entity_type="Solution",
                    project_id=project_id,
                    canonical_key=f"solution:{iss['id']}",
                    description=iss["solution"][:300],
                    source_ref=iss["verification_status"],
                )
                nodes_created += 1
                self.upsert_edge(
                    sol_node["id"],
                    e_node["id"],
                    "SOLVES",
                    source_evidence=iss["source_evidence"] or "Recorded solution",
                    verification_status="verified" if iss["verification_status"] == "verified" else "unverified",
                )
                edges_created += 1

        return {"nodes_synced": nodes_created, "edges_synced": edges_created}

    def list_nodes(
        self,
        project_id: str | None = None,
        entity_type: str | None = None,
        search: str | None = None,
        limit: int = 120,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if project_id:
            clauses.append("project_id = ?")
            params.append(project_id)
        if entity_type:
            clauses.append("entity_type = ?")
            params.append(entity_type)
        if search:
            clauses.append("(name LIKE ? OR description LIKE ?)")
            like = f"%{search.strip()}%"
            params.extend([like, like])
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit, offset])

        with self.db_manager.connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM knowledge_entities {where_sql} ORDER BY updated_at DESC LIMIT ? OFFSET ?;",
                tuple(params),
            ).fetchall()
        return [self._node_to_dict(r) for r in rows]

    def list_edges(
        self,
        project_id: str | None = None,
        relationship_type: str | None = None,
        limit: int = 250,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if project_id:
            clauses.append("(s.project_id = ? OR t.project_id = ?)")
            params.extend([project_id, project_id])
        if relationship_type:
            clauses.append("kr.relationship_type = ?")
            params.append(relationship_type)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)

        with self.db_manager.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT kr.*
                FROM knowledge_relationships kr
                JOIN knowledge_entities s ON s.id = kr.source_entity_id
                JOIN knowledge_entities t ON t.id = kr.target_entity_id
                {where_sql}
                ORDER BY kr.updated_at DESC
                LIMIT ?;
                """,
                tuple(params),
            ).fetchall()
        return [self._edge_to_dict(r) for r in rows]

    def get_node(self, node_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM knowledge_entities WHERE id = ?;", (node_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Knowledge node '{node_id}' not found.")
            return self._node_to_dict(row)

    def get_node_relationships(self, node_id: str, max_depth: int = 1) -> dict[str, Any]:
        """Bounded-depth BFS traversal from a starting knowledge node."""
        depth = max(1, min(max_depth, 4))
        root = self.get_node(node_id)
        visited_nodes: dict[str, dict[str, Any]] = {node_id: root}
        collected_edges: dict[str, dict[str, Any]] = {}
        queue: deque[tuple[str, int]] = deque([(node_id, 0)])

        with self.db_manager.connection() as conn:
            while queue:
                curr_id, curr_depth = queue.popleft()
                if curr_depth >= depth:
                    continue
                edge_rows = conn.execute(
                    """
                    SELECT * FROM knowledge_relationships
                    WHERE source_entity_id = ? OR target_entity_id = ?;
                    """,
                    (curr_id, curr_id),
                ).fetchall()
                for er in edge_rows:
                    edge = self._edge_to_dict(er)
                    collected_edges[edge["id"]] = edge
                    for neighbor_id in (edge["source_entity_id"], edge["target_entity_id"]):
                        if neighbor_id not in visited_nodes:
                            nrow = conn.execute(
                                "SELECT * FROM knowledge_entities WHERE id = ?;", (neighbor_id,)
                            ).fetchone()
                            if nrow:
                                visited_nodes[neighbor_id] = self._node_to_dict(nrow)
                                queue.append((neighbor_id, curr_depth + 1))

        return {
            "root": root,
            "nodes": list(visited_nodes.values()),
            "edges": list(collected_edges.values()),
        }

    @staticmethod
    def _node_to_dict(row: Any) -> dict[str, Any]:
        d = dict(row)
        d["properties"] = json.loads(d.pop("properties_json", "{}"))
        return d

    @staticmethod
    def _edge_to_dict(row: Any) -> dict[str, Any]:
        d = dict(row)
        d["metadata"] = json.loads(d.pop("metadata_json", "{}"))
        return d
