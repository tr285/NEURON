"""Cognitive Intelligence Engine & Antigravity Preparation Layer."""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.cognitive.intent import TaskIntent, classify_task_intent
from backend.cognitive.providers import ProviderRegistry
from backend.cognitive.selection import (
    estimate_tokens,
    select_and_compress_context,
)
from backend.core.exceptions import ResourceNotFoundError
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.memory.service import MemoryEngine
from backend.search.retrieval import HybridRetrievalEngine
from database.connection import DatabaseManager


class CognitiveIntelligenceEngine:
    """Task-aware context preparation, caching, and intelligence metrics."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        project_manager: ProjectManager,
        indexing_pipeline: IndexingPipeline,
        memory_engine: MemoryEngine,
        graph_engine: KnowledgeGraphEngine,
        retrieval_engine: HybridRetrievalEngine,
        offline_mode: bool = True,
    ) -> None:
        self.db_manager = db_manager
        self.project_manager = project_manager
        self.indexing_pipeline = indexing_pipeline
        self.memory_engine = memory_engine
        self.graph_engine = graph_engine
        self.retrieval_engine = retrieval_engine
        self.providers = ProviderRegistry(offline_mode=offline_mode)

    def classify_task_intent(
        self,
        task: str,
        project_id: str | None = None,
    ) -> TaskIntent:
        """Classify user task intent and identify active project."""
        projects = self.project_manager.list_projects()
        return classify_task_intent(task, projects=projects, explicit_project_id=project_id)

    def identify_active_project(
        self,
        task: str,
        explicit_project_id: str | None = None,
    ) -> dict[str, Any] | None:
        """Resolve the active project for a task without cross-project leakage."""
        intent = self.classify_task_intent(task, project_id=explicit_project_id)
        if not intent.active_project_id:
            return None
        return self.project_manager.get_project(intent.active_project_id)

    def retrieve_relevant_files(
        self,
        project_id: str,
        targets: list[str],
        limit: int = 12,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
        """Retrieve ranked files, symbols, and dependencies for target keywords."""
        file_scores: dict[str, tuple[float, dict[str, Any]]] = {}
        symbols_out: list[dict[str, Any]] = []
        deps: list[str] = []

        # 1. FTS5 search per target token
        for tok in targets[:6]:
            for hit in self.indexing_pipeline.search_files(tok, project_id=project_id, limit=10):
                fid = hit["id"]
                prev_score = file_scores[fid][0] if fid in file_scores else 0.0
                file_scores[fid] = (prev_score + 2.0, hit)

        # 2. Symbol & path matching via SQLite
        with self.db_manager.connection() as conn:
            for tok in targets[:6]:
                like = f"%{tok.lower()}%"
                sym_rows = conn.execute(
                    """
                    SELECT cs.*, f.relative_path, f.language, f.summary
                    FROM code_symbols cs
                    JOIN files f ON f.id = cs.file_id
                    WHERE cs.project_id = ?
                      AND (LOWER(cs.name) LIKE ? OR LOWER(cs.qualified_name) LIKE ?)
                    LIMIT 20;
                    """,
                    (project_id, like, like),
                ).fetchall()
                for sr in sym_rows:
                    sd = dict(sr)
                    symbols_out.append(sd)
                    fid = sd["file_id"]
                    prev_score = file_scores[fid][0] if fid in file_scores else 0.0
                    file_scores[fid] = (
                        prev_score + 2.5,
                        {
                            "id": fid,
                            "project_id": project_id,
                            "relative_path": sd["relative_path"],
                            "language": sd["language"],
                            "summary": sd["summary"],
                        },
                    )

            # Collect dependencies for selected files (or top project imports)
            target_fids = list(file_scores.keys())[:limit]
            if target_fids:
                placeholders = ",".join("?" for _ in target_fids)
                imp_rows = conn.execute(
                    f"""
                    SELECT DISTINCT module_name
                    FROM file_imports
                    WHERE file_id IN ({placeholders})
                    ORDER BY module_name ASC
                    LIMIT 30;
                    """,
                    tuple(target_fids),
                ).fetchall()
                deps = [r["module_name"] for r in imp_rows]

        ranked_files = [
            {**entry, "score": round(score, 2)}
            for score, entry in sorted(file_scores.values(), key=lambda x: x[0], reverse=True)
        ][:limit]
        return ranked_files, symbols_out[:30], deps

    def retrieve_project_decisions(self, project_id: str) -> list[dict[str, Any]]:
        return self.retrieval_engine.get_decisions(project_id)

    def retrieve_known_issues(self, project_id: str) -> list[dict[str, Any]]:
        return self.retrieval_engine.get_known_errors(project_id)

    def retrieve_verified_solutions(self, project_id: str) -> list[dict[str, Any]]:
        return self.retrieval_engine.get_verified_solutions(project_id)

    def estimate_context_tokens(self, text: str) -> int:
        return estimate_tokens(text)

    def enforce_context_budget(
        self,
        project_summary: str,
        files: list[dict[str, Any]],
        symbols: list[dict[str, Any]],
        memories: list[dict[str, Any]],
        decisions: list[dict[str, Any]],
        issues: list[dict[str, Any]],
        dependencies: list[str],
        context_budget: int,
    ):
        return select_and_compress_context(
            project_summary=project_summary,
            files=files,
            symbols=symbols,
            memories=memories,
            decisions=decisions,
            issues=issues,
            dependencies=dependencies,
            context_budget=context_budget,
        )

    def _compute_source_fingerprint(self, project_id: str | None) -> str:
        """Compute deterministic fingerprint from project, files, memories, decisions, and graph."""
        if not project_id:
            return "no-project"
        with self.db_manager.connection() as conn:
            proj = conn.execute(
                "SELECT updated_at, last_indexed_at FROM projects WHERE id = ?;", (project_id,)
            ).fetchone()
            mem_ts = conn.execute(
                "SELECT MAX(updated_at) AS ts, COUNT(*) AS cnt FROM memories WHERE project_id = ?;",
                (project_id,),
            ).fetchone()
            dec_ts = conn.execute(
                "SELECT MAX(updated_at) AS ts, COUNT(*) AS cnt FROM decisions WHERE project_id = ?;",
                (project_id,),
            ).fetchone()
            iss_ts = conn.execute(
                "SELECT MAX(updated_at) AS ts, COUNT(*) AS cnt FROM issue_records WHERE project_id = ?;",
                (project_id,),
            ).fetchone()
        raw = "|".join(
            [
                str(proj["updated_at"] if proj else ""),
                str(proj["last_indexed_at"] if proj else ""),
                str(mem_ts["ts"]),
                str(mem_ts["cnt"]),
                str(dec_ts["ts"]),
                str(dec_ts["cnt"]),
                str(iss_ts["ts"]),
                str(iss_ts["cnt"]),
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def _estimate_full_project_tokens(self, project_id: str | None) -> int:
        if not project_id:
            return 0
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT COALESCE(SUM(size_bytes), 0) AS total_bytes FROM files WHERE project_id = ? AND is_binary = 0;",
                (project_id,),
            ).fetchone()
        total_bytes = int(row["total_bytes"]) if row else 0
        return max(0, total_bytes // 4)

    def prepare_task_context(
        self,
        task: str,
        project_id: str | None = None,
        context_budget: int = 4000,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Execute full task-aware context preparation pipeline with safe caching."""
        t_start = time.perf_counter()
        intent = self.classify_task_intent(task, project_id=project_id)
        resolved_pid = intent.active_project_id
        fingerprint = self._compute_source_fingerprint(resolved_pid)
        cache_key = hashlib.sha256(
            f"{resolved_pid}:{task.strip().lower()}:{context_budget}".encode("utf-8")
        ).hexdigest()

        # Check safe cache (only if valid AND source_fingerprint matches)
        if use_cache:
            with self.db_manager.connection() as conn:
                cached = conn.execute(
                    """
                    SELECT * FROM intelligence_cache
                    WHERE cache_key = ? AND is_valid = 1 AND source_fingerprint = ?;
                    """,
                    (cache_key, fingerprint),
                ).fetchone()
            if cached:
                pkg = json.loads(cached["payload_json"])
                pkg["cache_hit"] = True
                pkg["freshness_status"] = "fresh"
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        "UPDATE intelligence_cache SET hit_count = hit_count + 1, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE cache_key = ?;",
                        (cache_key,),
                    )
                    conn.execute(
                        """
                        INSERT INTO intelligence_metrics (
                            id, project_id, package_id, retrieved_doc_count, relevant_file_count,
                            selected_context_bytes, estimated_tokens, full_project_tokens,
                            retrieval_latency_ms, preparation_latency_ms, cache_hit
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
                        """,
                        (
                            str(uuid.uuid4()),
                            resolved_pid,
                            pkg["package_id"],
                            len(pkg["relevant_files"]) + len(pkg["relevant_memories"]),
                            len(pkg["relevant_files"]),
                            len(cached["payload_json"]),
                            pkg["estimated_token_count"],
                            pkg["full_project_tokens"],
                            0.1,
                            round((time.perf_counter() - t_start) * 1000, 2),
                        ),
                    )
                return pkg

        # Retrieval stage
        t_ret = time.perf_counter()
        project_summary = "No active project identified."
        files: list[dict[str, Any]] = []
        symbols: list[dict[str, Any]] = []
        deps: list[str] = []
        memories: list[dict[str, Any]] = []
        decisions: list[dict[str, Any]] = []
        issues: list[dict[str, Any]] = []
        missing_info: list[str] = []
        conflicts: list[dict[str, Any]] = []

        if resolved_pid:
            proj = self.project_manager.get_project(resolved_pid)
            project_summary = (
                f"{proj['name']} ({proj['root_path']}) | Primary language: {proj['primary_language'] or 'unknown'} | "
                f"Files: {proj['file_count']} | Symbols: {proj['symbol_count']}"
            )
            targets = intent.target_components or [intent.category]
            files, symbols, deps = self.retrieve_relevant_files(resolved_pid, targets, limit=12)
            memories = self.retrieval_engine.search_memory(
                " ".join(targets[:4]) or task, project_id=resolved_pid, limit=10
            )
            decisions = self.retrieve_project_decisions(resolved_pid)
            issues = self.retrieve_known_issues(resolved_pid)

            with self.db_manager.connection() as conn:
                conflicts = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT conflict_type, description FROM memory_conflicts WHERE project_id = ? AND resolution_status = 'open' LIMIT 10;",
                        (resolved_pid,),
                    ).fetchall()
                ]

            if proj["file_count"] == 0:
                missing_info.append("Project has 0 indexed files; run indexing first.")
            elif not files:
                missing_info.append(
                    f"No indexed files matched target terms ({', '.join(targets[:5])})."
                )
        else:
            missing_info.append("No matching registered project found for this task.")

        retrieval_ms = round((time.perf_counter() - t_ret) * 1000, 2)

        # Selection & budget enforcement
        selection = self.enforce_context_budget(
            project_summary=project_summary,
            files=files,
            symbols=symbols,
            memories=memories,
            decisions=decisions,
            issues=issues,
            dependencies=deps,
            context_budget=context_budget,
        )

        full_tokens = self._estimate_full_project_tokens(resolved_pid)
        reduction_pct = (
            round(max(0.0, (1.0 - selection.estimated_token_count / full_tokens) * 100), 1)
            if full_tokens > 0
            else 0.0
        )

        package_id = str(uuid.uuid4())
        prep_ms = round((time.perf_counter() - t_start) * 1000, 2)
        now_iso = datetime.now(timezone.utc).isoformat()

        package: dict[str, Any] = {
            "package_id": package_id,
            "project_id": resolved_pid,
            "task": task.strip(),
            "intent": intent.to_dict(),
            "project_summary": project_summary,
            "relevant_files": selection.relevant_files,
            "relevant_symbols": selection.relevant_symbols,
            "relevant_memories": selection.relevant_memories,
            "decisions": selection.decisions,
            "known_issues": selection.known_issues,
            "verified_solutions": selection.verified_solutions,
            "dependencies": selection.dependencies,
            "source_references": selection.source_references,
            "conflicts": conflicts,
            "missing_information": missing_info,
            "included_reasons": selection.included_reasons,
            "excluded_reasons": selection.excluded_reasons,
            "estimated_token_count": selection.estimated_token_count,
            "context_budget": context_budget,
            "full_project_tokens": full_tokens,
            "context_reduction_percent": reduction_pct,
            "retrieval_latency_ms": retrieval_ms,
            "preparation_latency_ms": prep_ms,
            "freshness_status": "fresh",
            "cache_hit": False,
            "generated_at": now_iso,
        }

        pkg_json = json.dumps(package)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO context_packages (
                    id, project_id, task, intent_category, package_json,
                    estimated_token_count, context_budget, full_project_tokens,
                    freshness_status, source_fingerprint, retrieval_latency_ms, preparation_latency_ms
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'fresh', ?, ?, ?);
                """,
                (
                    package_id,
                    resolved_pid,
                    task.strip(),
                    intent.category,
                    pkg_json,
                    selection.estimated_token_count,
                    context_budget,
                    full_tokens,
                    fingerprint,
                    retrieval_ms,
                    prep_ms,
                ),
            )
            conn.execute(
                """
                INSERT INTO intelligence_cache (
                    cache_key, project_id, cache_type, source_fingerprint, payload_json, hit_count, is_valid
                )
                VALUES (?, ?, 'context_package', ?, ?, 0, 1)
                ON CONFLICT(cache_key) DO UPDATE SET
                    source_fingerprint = excluded.source_fingerprint,
                    payload_json = excluded.payload_json,
                    is_valid = 1,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now');
                """,
                (cache_key, resolved_pid, fingerprint, pkg_json),
            )
            conn.execute(
                """
                INSERT INTO intelligence_metrics (
                    id, project_id, package_id, retrieved_doc_count, relevant_file_count,
                    selected_context_bytes, estimated_tokens, full_project_tokens,
                    retrieval_latency_ms, preparation_latency_ms, cache_hit
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0);
                """,
                (
                    str(uuid.uuid4()),
                    resolved_pid,
                    package_id,
                    len(selection.relevant_files) + len(selection.relevant_memories),
                    len(selection.relevant_files),
                    len(pkg_json),
                    selection.estimated_token_count,
                    full_tokens,
                    retrieval_ms,
                    prep_ms,
                ),
            )
            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'context_prepared', 'cognitive_engine', ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    resolved_pid,
                    f"Prepared context ({intent.category}, {selection.estimated_token_count} est. tokens)",
                    json.dumps({"package_id": package_id, "intent": intent.category}),
                ),
            )

        return package

    def get_context_package(self, package_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM context_packages WHERE id = ?;", (package_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Context package '{package_id}' not found.")
            pkg = json.loads(row["package_json"])
            current_fp = self._compute_source_fingerprint(row["project_id"])
            pkg["freshness_status"] = "fresh" if current_fp == row["source_fingerprint"] else "stale"
            return pkg

    def get_metrics(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            agg = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_preparations,
                    COALESCE(SUM(cache_hit), 0) AS cache_hits,
                    COALESCE(AVG(retrieval_latency_ms), 0.0) AS avg_retrieval_ms,
                    COALESCE(AVG(preparation_latency_ms), 0.0) AS avg_preparation_ms,
                    COALESCE(AVG(estimated_tokens), 0.0) AS avg_selected_tokens,
                    COALESCE(AVG(full_project_tokens), 0.0) AS avg_full_project_tokens
                FROM intelligence_metrics;
                """
            ).fetchone()
            recent = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM intelligence_metrics ORDER BY created_at DESC LIMIT 20;"
                ).fetchall()
            ]
        total = int(agg["total_preparations"])
        hits = int(agg["cache_hits"])
        return {
            "total_preparations": total,
            "cache_hits": hits,
            "cache_misses": max(0, total - hits),
            "avg_retrieval_latency_ms": round(float(agg["avg_retrieval_ms"]), 2),
            "avg_preparation_latency_ms": round(float(agg["avg_preparation_ms"]), 2),
            "avg_selected_tokens": round(float(agg["avg_selected_tokens"]), 1),
            "avg_full_project_tokens": round(float(agg["avg_full_project_tokens"]), 1),
            "recent": recent,
        }

    def get_cache_stats(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_entries,
                    COALESCE(SUM(CASE WHEN is_valid = 1 THEN 1 ELSE 0 END), 0) AS valid_entries,
                    COALESCE(SUM(hit_count), 0) AS total_hits
                FROM intelligence_cache;
                """
            ).fetchone()
        return {
            "total_entries": int(row["total_entries"]),
            "valid_entries": int(row["valid_entries"]),
            "total_hits": int(row["total_hits"]),
        }

    def invalidate_cache(self, project_id: str | None = None) -> dict[str, int]:
        with self.db_manager.transaction() as conn:
            if project_id:
                cur = conn.execute(
                    "UPDATE intelligence_cache SET is_valid = 0, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE project_id = ? AND is_valid = 1;",
                    (project_id,),
                )
            else:
                cur = conn.execute(
                    "UPDATE intelligence_cache SET is_valid = 0, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE is_valid = 1;"
                )
            return {"invalidated_entries": cur.rowcount}
