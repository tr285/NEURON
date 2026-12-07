"""FastAPI route handlers for NEURON Phase 1."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response

from backend.core.events import EventVisibility
from backend.core.ws_auth import authenticate_websocket

from backend.api.schemas import (
    AntigravityConfigRequest,
    ApprovalDecisionRequest,
    CacheInvalidateRequest,
    ClassifyIntentRequest,
    CNNInspectRequest,
    ComputerActionExecuteRequest,
    ComputerControlToggleRequest,
    DatabaseHealth,
    DatabaseOverviewResponse,
    DecisionCreateRequest,
    EmployeeActionRequest,
    FileSearchHit,
    GenerateReportRequest,
    GraphEdgeCreateRequest,
    GraphNodeCreateRequest,
    HealthResponse,
    IndexedFileItem,
    IndexingErrorItem,
    IndexingJobResponse,
    IndexTriggerRequest,
    IssueCreateRequest,
    MacCommandControlRequest,
    MacCommandRequest,
    MacSourceRegisterRequest,
    MacSourceStatusRequest,
    ManagerReportRequest,
    MemoryCreateRequest,
    MemoryUpdateRequest,
    MonitoringUpdateRequest,
    NotificationUpdateRequest,
    ObjectiveCreateRequest,
    OrgManagerReportRequest,
    OrgMeetingCreateRequest,
    OverviewResponse,
    PrepareContextRequest,
    ProjectDetailResponse,
    ProjectRegisterRequest,
    ProjectSummaryItem,
    SettingItem,
    SettingUpdateRequest,
    SystemResourcesResponse,
    VoiceSettingsRequest,
    VoiceSpeakRequest,
    WorldAgentCommandRequest,
    WorldSettingsUpdateRequest,
    WorldTaskCreateRequest,
)
from backend.cognitive.engine import CognitiveIntelligenceEngine
from backend.core.config import Settings
from backend.core.exceptions import ResourceNotFoundError
from backend.core.resource_monitor import ResourceMonitor
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.memory.consolidation import MemoryConsolidationEngine
from backend.memory.service import MemoryEngine
from backend.reports.generator import TechnicalReportGenerator
from backend.search.retrieval import HybridRetrievalEngine
from database.connection import DatabaseManager
from database.migrator import MigrationRunner

router = APIRouter(prefix="/api/v1", tags=["v1"])


def _get_state(request: Request) -> tuple[Settings, DatabaseManager, MigrationRunner, ResourceMonitor]:
    state = request.app.state
    return state.settings, state.db_manager, state.migration_runner, state.resource_monitor


def _emit_live(
    request: Request,
    event_type: str,
    project_id: str | None = None,
    source_entity: str | None = None,
    target_entity: str | None = None,
    operation_status: str = "completed",
    duration_ms: float | None = None,
    metadata: dict | None = None,
    visibility: EventVisibility = EventVisibility.PRIVATE,
) -> None:
    """Emit a live event with proper visibility and scope.
    
    By default emits PRIVATE events visible only to the emitting user.
    Callers can override visibility for USER, TENANT, or GLOBAL events.
    """
    bus = getattr(request.app.state, "event_bus", None)
    if bus is not None:
        # Extract user identity from authenticated user (default to "local" in local dev mode)
        settings = getattr(request.app.state, "settings", None)
        is_prod = str(getattr(settings, "environment", "development")).lower() == "production"
        emitting_user_id: str | None = None if is_prod else "local"
        tenant_id = None
        if hasattr(request.state, "user") and request.state.user:
            user_id = request.state.user.get("id")
            if user_id:
                emitting_user_id = user_id
                # TODO: Extract tenant_id from user profile when multi-tenant is implemented
        if visibility == EventVisibility.PRIVATE and not emitting_user_id:
            return
        
        bus.emit(
            event_type=event_type,
            project_id=project_id,
            source_entity=source_entity,
            target_entity=target_entity,
            operation_status=operation_status,
            duration_ms=duration_ms,
            metadata=metadata,
            visibility=visibility,
            user_scope=emitting_user_id if visibility == EventVisibility.USER else None,
            tenant_id=tenant_id if visibility == EventVisibility.TENANT else None,
            emitting_user_id=emitting_user_id if visibility == EventVisibility.PRIVATE else None,
        )


def _build_health(
    settings: Settings,
    db_manager: DatabaseManager,
    migration_runner: MigrationRunner,
) -> HealthResponse:
    connected = False
    journal_mode = "unknown"
    integrity_ok = False
    schema_version = 0

    try:
        with db_manager.connection() as conn:
            conn.execute("SELECT 1;").fetchone()
            connected = True
        journal_mode = db_manager.get_journal_mode()
        integrity_ok = db_manager.check_integrity()
        schema_version = migration_runner.get_status().current_version
    except Exception:
        connected = False

    status = "healthy" if (connected and integrity_ok) else "degraded"
    return HealthResponse(
        status=status,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        offline_mode=settings.offline_mode,
        timestamp=datetime.now(timezone.utc).isoformat(),
        database=DatabaseHealth(
            connected=connected,
            journal_mode=journal_mode,
            integrity_ok=integrity_ok,
            schema_version=schema_version,
            size_bytes=db_manager.get_database_size_bytes(),
        ),
    )


def _build_database_overview(
    db_manager: DatabaseManager,
    migration_runner: MigrationRunner,
) -> DatabaseOverviewResponse:
    mig_status = migration_runner.get_status()
    return DatabaseOverviewResponse(
        journal_mode=db_manager.get_journal_mode(),
        integrity_ok=db_manager.check_integrity(),
        schema_version=mig_status.current_version,
        applied_migrations=mig_status.applied_versions,
        pending_migrations=mig_status.pending_versions,
        database_size_bytes=db_manager.get_database_size_bytes(),
        table_counts=db_manager.get_table_counts(),
    )


def _build_resources(
    db_manager: DatabaseManager,
    resource_monitor: ResourceMonitor,
) -> SystemResourcesResponse:
    snap = resource_monitor.snapshot(db_manager.get_database_size_bytes())
    return SystemResourcesResponse(
        cpu_percent=snap.cpu_percent,
        process_cpu_percent=snap.process_cpu_percent,
        memory_used_mb=snap.memory_used_mb,
        memory_total_mb=snap.memory_total_mb,
        memory_percent=snap.memory_percent,
        process_memory_mb=snap.process_memory_mb,
        disk_free_gb=snap.disk_free_gb,
        disk_total_gb=snap.disk_total_gb,
        database_size_bytes=snap.database_size_bytes,
        uptime_seconds=snap.uptime_seconds,
        architecture=snap.architecture,
        os_version=snap.os_version,
    )


@router.get("/health", response_model=HealthResponse)
def get_health(request: Request) -> HealthResponse:
    """Return real backend and SQLite database health status."""
    settings, db_manager, migration_runner, _ = _get_state(request)
    return _build_health(settings, db_manager, migration_runner)


@router.get("/system/resources", response_model=SystemResourcesResponse)
def get_system_resources(request: Request) -> SystemResourcesResponse:
    """Return real CPU, RAM, disk, and database size metrics."""
    _, db_manager, _, resource_monitor = _get_state(request)
    return _build_resources(db_manager, resource_monitor)


@router.get("/database/overview", response_model=DatabaseOverviewResponse)
def get_database_overview(request: Request) -> DatabaseOverviewResponse:
    """Return real SQLite schema version, integrity, and table row counts."""
    _, db_manager, migration_runner, _ = _get_state(request)
    return _build_database_overview(db_manager, migration_runner)


@router.get("/database/backups")
def list_database_backups(request: Request) -> list[dict[str, Any]]:
    """List verified SQLite backups."""
    from database.backup import DatabaseBackupManager

    settings, db_manager, _, _ = _get_state(request)
    bm = DatabaseBackupManager(db_manager, backups_dir=settings.data_dir / "backups")
    return [b.to_dict() for b in bm.list_backups()]


@router.post("/database/backups", status_code=201)
def create_database_backup(request: Request, label: str | None = None) -> dict[str, Any]:
    """Create a WAL-safe online SQLite backup."""
    from database.backup import DatabaseBackupManager

    settings, db_manager, _, _ = _get_state(request)
    bm = DatabaseBackupManager(db_manager, backups_dir=settings.data_dir / "backups")
    return bm.create_backup(label=label).to_dict()


@router.post("/database/restore")
def restore_database_backup(request: Request, filename: str) -> dict[str, Any]:
    """Restore a verified SQLite backup into the active database."""
    from database.backup import BackupError, DatabaseBackupManager

    settings, db_manager, _, _ = _get_state(request)
    bm = DatabaseBackupManager(db_manager, backups_dir=settings.data_dir / "backups")
    try:
        return bm.restore_backup(filename, migrations_dir=settings.migrations_dir)
    except BackupError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/overview", response_model=OverviewResponse)
def get_overview(request: Request) -> OverviewResponse:
    """Return consolidated real health, resources, and database overview."""
    settings, db_manager, migration_runner, resource_monitor = _get_state(request)
    return OverviewResponse(
        health=_build_health(settings, db_manager, migration_runner),
        resources=_build_resources(db_manager, resource_monitor),
        database=_build_database_overview(db_manager, migration_runner),
    )


@router.get("/settings", response_model=list[SettingItem])
def list_settings(request: Request) -> list[SettingItem]:
    """List persisted application settings from SQLite."""
    _, db_manager, _, _ = _get_state(request)
    with db_manager.connection() as conn:
        rows = conn.execute(
            "SELECT key, value, value_type, description, updated_at FROM application_settings ORDER BY key ASC;"
        ).fetchall()
    return [
        SettingItem(
            key=row["key"],
            value=row["value"],
            value_type=row["value_type"],
            description=row["description"],
            updated_at=row["updated_at"],
        )
        for row in rows
    ]


@router.put("/settings/{key}", response_model=SettingItem)
def update_setting(key: str, payload: SettingUpdateRequest, request: Request) -> SettingItem:
    """Update an existing application setting in SQLite."""
    _, db_manager, _, _ = _get_state(request)
    with db_manager.transaction() as conn:
        existing = conn.execute(
            "SELECT key FROM application_settings WHERE key = ?;",
            (key,),
        ).fetchone()
        if not existing:
            raise ResourceNotFoundError(
                f"Setting '{key}' not found.",
                details={"key": key},
            )
        conn.execute(
            """
            UPDATE application_settings
            SET value = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE key = ?;
            """,
            (payload.value, key),
        )
        row = conn.execute(
            "SELECT key, value, value_type, description, updated_at FROM application_settings WHERE key = ?;",
            (key,),
        ).fetchone()
    return SettingItem(
        key=row["key"],
        value=row["value"],
        value_type=row["value_type"],
        description=row["description"],
        updated_at=row["updated_at"],
    )


# --- Phase 2: Approved Projects, Indexing, Files & Search ---


def _get_phase2_services(request: Request) -> tuple[ProjectManager, IndexingPipeline]:
    return request.app.state.project_manager, request.app.state.indexing_pipeline


@router.get("/projects", response_model=list[ProjectSummaryItem])
def list_projects(request: Request) -> list[ProjectSummaryItem]:
    """List all registered approved project directories."""
    pm, _ = _get_phase2_services(request)
    return [ProjectSummaryItem(**p) for p in pm.list_projects()]


@router.post("/projects", response_model=ProjectDetailResponse, status_code=201)
def register_project(payload: ProjectRegisterRequest, request: Request) -> ProjectDetailResponse:
    """Validate and register an approved local project directory."""
    pm, _ = _get_phase2_services(request)
    project = pm.register_project(
        root_path=payload.root_path,
        name=payload.name,
        description=payload.description,
    )
    return ProjectDetailResponse(**project)


@router.get("/projects/{project_id}", response_model=ProjectDetailResponse)
def get_project(project_id: str, request: Request) -> ProjectDetailResponse:
    """Get detailed metadata, language breakdown, and stats for a project."""
    pm, _ = _get_phase2_services(request)
    return ProjectDetailResponse(**pm.get_project(project_id))


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, request: Request) -> None:
    """Unregister a project from NEURON's index (never deletes user files)."""
    pm, _ = _get_phase2_services(request)
    pm.remove_project(project_id)


@router.post("/projects/{project_id}/pause", response_model=ProjectDetailResponse)
def pause_project(project_id: str, request: Request) -> ProjectDetailResponse:
    """Pause indexing for a project."""
    pm, _ = _get_phase2_services(request)
    return ProjectDetailResponse(**pm.set_project_status(project_id, "paused"))


@router.post("/projects/{project_id}/resume", response_model=ProjectDetailResponse)
def resume_project(project_id: str, request: Request) -> ProjectDetailResponse:
    """Resume indexing for a paused project."""
    pm, _ = _get_phase2_services(request)
    return ProjectDetailResponse(**pm.set_project_status(project_id, "active"))


@router.post("/projects/{project_id}/index", response_model=IndexingJobResponse)
def trigger_project_index(
    project_id: str,
    payload: IndexTriggerRequest,
    request: Request,
) -> IndexingJobResponse:
    """Trigger incremental or full re-indexing for an approved project."""
    _, pipeline = _get_phase2_services(request)
    if payload.sync:
        job = pipeline.run_index_sync(project_id, force_reindex=payload.force_reindex)
    else:
        job = pipeline.start_background_index(project_id, force_reindex=payload.force_reindex)
    _emit_live(
        request,
        "indexing_completed" if job["status"] == "completed" else "indexing_started",
        project_id=project_id,
        source_entity=project_id,
        operation_status=job["status"],
        metadata={"total_files": job["total_files"], "error_count": job["error_count"]},
    )
    return IndexingJobResponse(**job)


@router.get("/projects/{project_id}/jobs", response_model=list[IndexingJobResponse])
def list_project_jobs(project_id: str, request: Request) -> list[IndexingJobResponse]:
    """List recent indexing jobs for a project."""
    pm, pipeline = _get_phase2_services(request)
    pm.get_project(project_id)
    return [IndexingJobResponse(**j) for j in pipeline.list_project_jobs(project_id)]


@router.get("/jobs/{job_id}", response_model=IndexingJobResponse)
def get_job(job_id: str, request: Request) -> IndexingJobResponse:
    """Get status and metrics for an indexing job."""
    _, pipeline = _get_phase2_services(request)
    return IndexingJobResponse(**pipeline.get_job(job_id))


@router.post("/jobs/{job_id}/cancel", response_model=IndexingJobResponse)
def cancel_job(job_id: str, request: Request) -> IndexingJobResponse:
    """Request cancellation of a running indexing job."""
    _, pipeline = _get_phase2_services(request)
    pipeline.cancel_job(job_id)
    return IndexingJobResponse(**pipeline.get_job(job_id))


@router.get("/projects/{project_id}/files", response_model=list[IndexedFileItem])
def list_project_files(project_id: str, request: Request, limit: int = 200) -> list[IndexedFileItem]:
    """List indexed files for a project."""
    pm, pipeline = _get_phase2_services(request)
    pm.get_project(project_id)
    return [IndexedFileItem(**f) for f in pipeline.list_project_files(project_id, limit=min(limit, 1000))]


@router.get("/projects/{project_id}/errors", response_model=list[IndexingErrorItem])
def list_project_errors(project_id: str, request: Request) -> list[IndexingErrorItem]:
    """List indexing and parser errors for a project."""
    pm, pipeline = _get_phase2_services(request)
    pm.get_project(project_id)
    return [IndexingErrorItem(**e) for e in pipeline.list_project_errors(project_id)]


@router.get("/files/{file_id}")
def get_file_details(file_id: str, request: Request) -> dict:
    """Get file metadata, extracted code symbols, and imports."""
    _, pipeline = _get_phase2_services(request)
    return pipeline.get_file_details(file_id)


@router.get("/search/files", response_model=list[FileSearchHit])
def search_files(
    q: str,
    request: Request,
    project_id: str | None = None,
    limit: int = 25,
) -> list[FileSearchHit]:
    """Full-text search across indexed files and code symbols via SQLite FTS5."""
    _, pipeline = _get_phase2_services(request)
    return [FileSearchHit(**hit) for hit in pipeline.search_files(q, project_id=project_id, limit=min(limit, 100))]


# --- Phase 3: Persistent Memory, Knowledge Graph, Retrieval & Activity ---


def _get_phase3_services(
    request: Request,
) -> tuple[MemoryEngine, KnowledgeGraphEngine, MemoryConsolidationEngine, HybridRetrievalEngine]:
    s = request.app.state
    return s.memory_engine, s.graph_engine, s.consolidation_engine, s.retrieval_engine


@router.post("/memory", status_code=201)
def create_memory(payload: MemoryCreateRequest, request: Request) -> dict:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.create_memory(
        title=payload.title,
        content=payload.content,
        project_id=payload.project_id,
        category=payload.category,
        memory_type=payload.memory_type,
        source=payload.source,
        importance=payload.importance,
        tags=payload.tags,
        is_pinned=payload.is_pinned,
        sources=[s.model_dump() for s in payload.sources],
    )


@router.get("/memory")
def list_memories(
    request: Request,
    project_id: str | None = None,
    category: str | None = None,
    lifecycle_status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.list_memories(
        project_id=project_id,
        category=category,
        lifecycle_status=lifecycle_status,
        limit=min(limit, 200),
        offset=max(0, offset),
    )


@router.get("/memory/{memory_id}")
def get_memory(memory_id: str, request: Request, project_id: str | None = None) -> dict:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.get_memory(memory_id, project_id=project_id)


@router.put("/memory/{memory_id}")
def update_memory(memory_id: str, payload: MemoryUpdateRequest, request: Request) -> dict:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.update_memory(
        memory_id=memory_id,
        title=payload.title,
        content=payload.content,
        lifecycle_status=payload.lifecycle_status,
        importance=payload.importance,
        is_pinned=payload.is_pinned,
        tags=payload.tags,
        change_reason=payload.change_reason,
    )


@router.delete("/memory/{memory_id}", status_code=204)
def delete_memory(memory_id: str, request: Request, hard_delete: bool = False) -> None:
    mem, _, _, _ = _get_phase3_services(request)
    mem.delete_memory(memory_id, hard_delete=hard_delete)


@router.get("/memory/{memory_id}/history")
def get_memory_history(memory_id: str, request: Request) -> list[dict]:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.get_memory_history(memory_id)


@router.post("/decisions", status_code=201)
def create_decision(payload: DecisionCreateRequest, request: Request) -> dict:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.create_decision(**payload.model_dump())


@router.post("/issues", status_code=201)
def create_issue(payload: IssueCreateRequest, request: Request) -> dict:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.create_issue(**payload.model_dump())


@router.get("/projects/{project_id}/memory")
def get_project_memory(project_id: str, request: Request) -> list[dict]:
    pm, _ = _get_phase2_services(request)
    pm.get_project(project_id)
    _, _, _, retrieval = _get_phase3_services(request)
    return retrieval.get_project_memory(project_id)


@router.get("/projects/{project_id}/decisions")
def get_project_decisions(project_id: str, request: Request) -> list[dict]:
    pm, _ = _get_phase2_services(request)
    pm.get_project(project_id)
    _, _, _, retrieval = _get_phase3_services(request)
    return retrieval.get_decisions(project_id)


@router.get("/projects/{project_id}/issues")
def get_project_issues(
    project_id: str,
    request: Request,
    verification_status: str | None = None,
) -> list[dict]:
    pm, _ = _get_phase2_services(request)
    pm.get_project(project_id)
    mem, _, _, _ = _get_phase3_services(request)
    v_filter = verification_status if verification_status in {"verified", "unverified"} else None
    return mem.list_issues(project_id, verification_status=v_filter)  # type: ignore[arg-type]


@router.get("/projects/{project_id}/history")
def get_project_history(project_id: str, request: Request, limit: int = 30) -> list[dict]:
    pm, _ = _get_phase2_services(request)
    pm.get_project(project_id)
    _, _, _, retrieval = _get_phase3_services(request)
    return retrieval.get_recent_project_history(project_id, limit=min(limit, 100))


@router.post("/projects/{project_id}/consolidate")
def consolidate_project_memory(project_id: str, request: Request) -> dict:
    _, _, consolidation, _ = _get_phase3_services(request)
    return consolidation.consolidate_project(project_id)


@router.post("/projects/{project_id}/graph/sync")
def sync_project_graph(project_id: str, request: Request) -> dict:
    _, graph, _, _ = _get_phase3_services(request)
    return graph.sync_project_graph(project_id)


@router.get("/graph")
def get_graph(
    request: Request,
    project_id: str | None = None,
    entity_type: str | None = None,
    search: str | None = None,
    limit: int = 120,
) -> dict:
    _, graph, _, _ = _get_phase3_services(request)
    nodes = graph.list_nodes(
        project_id=project_id,
        entity_type=entity_type,
        search=search,
        limit=min(limit, 300),
    )
    node_ids = {n["id"] for n in nodes}
    all_edges = graph.list_edges(project_id=project_id, limit=min(limit * 3, 600))
    edges = [
        e for e in all_edges
        if e["source_entity_id"] in node_ids and e["target_entity_id"] in node_ids
    ]
    return {"nodes": nodes, "edges": edges}


@router.get("/graph/nodes")
def list_graph_nodes(
    request: Request,
    project_id: str | None = None,
    entity_type: str | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict]:
    _, graph, _, _ = _get_phase3_services(request)
    return graph.list_nodes(
        project_id=project_id,
        entity_type=entity_type,
        search=search,
        limit=min(limit, 300),
        offset=max(0, offset),
    )


@router.post("/graph/nodes", status_code=201)
def create_graph_node(payload: GraphNodeCreateRequest, request: Request) -> dict:
    _, graph, _, _ = _get_phase3_services(request)
    return graph.upsert_node(**payload.model_dump())


@router.get("/graph/edges")
def list_graph_edges(
    request: Request,
    project_id: str | None = None,
    relationship_type: str | None = None,
    limit: int = 200,
) -> list[dict]:
    _, graph, _, _ = _get_phase3_services(request)
    return graph.list_edges(
        project_id=project_id,
        relationship_type=relationship_type,
        limit=min(limit, 500),
    )


@router.post("/graph/edges", status_code=201)
def create_graph_edge(payload: GraphEdgeCreateRequest, request: Request) -> dict:
    _, graph, _, _ = _get_phase3_services(request)
    return graph.upsert_edge(**payload.model_dump())


@router.delete("/graph/edges/{edge_id}", status_code=204)
def delete_graph_edge(edge_id: str, request: Request) -> None:
    _, graph, _, _ = _get_phase3_services(request)
    graph.delete_edge(edge_id)


@router.get("/graph/nodes/{node_id}")
def get_graph_node(node_id: str, request: Request) -> dict:
    _, graph, _, _ = _get_phase3_services(request)
    return graph.get_node(node_id)


@router.get("/graph/nodes/{node_id}/relationships")
def get_graph_node_relationships(node_id: str, request: Request, depth: int = 1) -> dict:
    _, graph, _, _ = _get_phase3_services(request)
    return graph.get_node_relationships(node_id, max_depth=depth)


@router.get("/search/memory")
def search_memory(
    q: str,
    request: Request,
    project_id: str | None = None,
    category: str | None = None,
    include_outdated: bool = False,
    limit: int = 20,
) -> list[dict]:
    _, _, _, retrieval = _get_phase3_services(request)
    return retrieval.search_memory(
        query=q,
        project_id=project_id,
        category=category,
        include_outdated=include_outdated,
        limit=min(limit, 100),
    )


@router.get("/activity")
def list_activity_events(request: Request, project_id: str | None = None, limit: int = 50) -> list[dict]:
    mem, _, _, _ = _get_phase3_services(request)
    return mem.list_activity_events(project_id=project_id, limit=min(limit, 200))


# --- Phase 4: Cognitive Intelligence Engine & Technical Reports ---


def _get_phase4_services(
    request: Request,
) -> tuple[CognitiveIntelligenceEngine, TechnicalReportGenerator]:
    s = request.app.state
    return s.cognitive_engine, s.report_generator


@router.post("/intelligence/classify")
def classify_intent(payload: ClassifyIntentRequest, request: Request) -> dict:
    cog, _ = _get_phase4_services(request)
    return cog.classify_task_intent(payload.task, project_id=payload.project_id).to_dict()


@router.post("/intelligence/context")
def prepare_context(payload: PrepareContextRequest, request: Request) -> dict:
    cog, _ = _get_phase4_services(request)
    pkg = cog.prepare_task_context(
        task=payload.task,
        project_id=payload.project_id,
        context_budget=payload.context_budget,
        use_cache=payload.use_cache,
    )
    _emit_live(
        request,
        "context_prepared",
        project_id=pkg.get("project_id"),
        source_entity=pkg.get("project_id"),
        target_entity=pkg.get("package_id"),
        duration_ms=pkg.get("preparation_latency_ms"),
        metadata={
            "intent": pkg["intent"]["category"],
            "estimated_tokens": pkg["estimated_token_count"],
            "file_paths": [f["relative_path"] for f in pkg.get("relevant_files", [])],
        },
    )
    return pkg


@router.post("/intelligence/analyze")
def analyze_task(payload: PrepareContextRequest, request: Request) -> dict:
    cog, rep = _get_phase4_services(request)
    pkg = cog.prepare_task_context(
        task=payload.task,
        project_id=payload.project_id,
        context_budget=payload.context_budget,
        use_cache=payload.use_cache,
    )
    report = None
    if pkg.get("project_id"):
        report = rep.generate_report(
            project_id=pkg["project_id"],
            report_type="architecture_analysis",
            export_format="markdown",
        )
    return {"context_package": pkg, "analysis_report": report}


@router.get("/intelligence/context/{package_id}")
def get_context_package(package_id: str, request: Request) -> dict:
    cog, _ = _get_phase4_services(request)
    return cog.get_context_package(package_id)


@router.get("/intelligence/metrics")
def get_intelligence_metrics(request: Request) -> dict:
    cog, _ = _get_phase4_services(request)
    return cog.get_metrics()


@router.get("/intelligence/cache")
def get_intelligence_cache(request: Request) -> dict:
    cog, _ = _get_phase4_services(request)
    return cog.get_cache_stats()


@router.post("/intelligence/cache/invalidate")
def invalidate_intelligence_cache(payload: CacheInvalidateRequest, request: Request) -> dict:
    cog, _ = _get_phase4_services(request)
    return cog.invalidate_cache(project_id=payload.project_id)


@router.post("/intelligence/reports", status_code=201)
def create_technical_report(payload: GenerateReportRequest, request: Request) -> dict:
    _, rep = _get_phase4_services(request)
    return rep.generate_report(
        project_id=payload.project_id,
        report_type=payload.report_type,
        export_format=payload.format,
    )


@router.get("/reports")
def list_reports(request: Request, project_id: str | None = None) -> list[dict]:
    _, rep = _get_phase4_services(request)
    return rep.list_reports(project_id=project_id)


@router.get("/reports/{report_id}")
def get_report(report_id: str, request: Request) -> dict:
    _, rep = _get_phase4_services(request)
    return rep.get_report(report_id)


@router.get("/reports/{report_id}/export")
def export_report(
    report_id: str,
    request: Request,
    fmt: str = "markdown",
) -> Response:
    _, rep = _get_phase4_services(request)
    resolved_fmt = fmt if fmt in {"markdown", "html", "pdf"} else "markdown"
    content_bytes, media_type, filename = rep.export_report(report_id, resolved_fmt)  # type: ignore[arg-type]
    return Response(
        content=content_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# --- Phase 5: Antigravity MCP Bridge ---


@router.get("/antigravity/status")
def get_antigravity_status(request: Request) -> dict:
    from backend.integrations.antigravity.config import AntigravityConfigInstaller

    installer = AntigravityConfigInstaller()
    with request.app.state.db_manager.connection() as conn:
        recent_calls = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, project_id, summary, payload_json, created_at
                FROM activity_events
                WHERE event_type = 'mcp_tool_called'
                ORDER BY created_at DESC
                LIMIT 25;
                """
            ).fetchall()
        ]
    return {
        "workspace_config": installer.inspect_status("workspace"),
        "global_config": installer.inspect_status("global"),
        "recent_tool_calls": recent_calls,
    }


@router.post("/antigravity/install")
def install_antigravity_config(payload: AntigravityConfigRequest) -> dict:
    from backend.integrations.antigravity.config import AntigravityConfigInstaller

    return AntigravityConfigInstaller().install(scope=payload.scope)


@router.post("/antigravity/uninstall")
def uninstall_antigravity_config(payload: AntigravityConfigRequest) -> dict:
    from backend.integrations.antigravity.config import AntigravityConfigInstaller

    return AntigravityConfigInstaller().uninstall(scope=payload.scope)


@router.post("/antigravity/test")
async def test_antigravity_mcp_handshake(request: Request) -> dict:
    """Perform a real MCP stdio client handshake, tool discovery, and system status call."""
    import time
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from backend.integrations.antigravity.config import build_neuron_server_entry

    entry = build_neuron_server_entry()
    params = StdioServerParameters(
        command=entry["command"],
        args=entry["args"],
        cwd=entry["cwd"],
        env={"NEURON_DB_PATH": str(request.app.state.settings.db_path)},
    )
    t0 = time.perf_counter()
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init_res = await session.initialize()
            init_ms = (time.perf_counter() - t0) * 1000
            tools_res = await session.list_tools()
            tool_names = [t.name for t in tools_res.tools]
            call_res = await session.call_tool("neuron_get_system_status", {})
            total_ms = (time.perf_counter() - t0) * 1000
    _emit_live(
        request,
        "mcp_handshake",
        source_entity="Antigravity",
        target_entity="NEURON",
        duration_ms=round(total_ms, 2),
        metadata={"tools_count": len(tool_names)},
    )
    return {
        "connected": True,
        "server_name": init_res.server_info.name if init_res.server_info else "NEURON",
        "protocol_version": init_res.protocol_version,
        "tools_count": len(tool_names),
        "tools": tool_names,
        "init_latency_ms": round(init_ms, 2),
        "total_handshake_ms": round(total_ms, 2),
        "sample_status_ok": not call_res.is_error,
    }


# --- Phase 6: Dashboard Summary & Live Activity WebSocket ---


@router.get("/dashboard/summary")
def get_dashboard_summary(request: Request) -> dict:
    """Return real consolidated counts for the NEURON Control Center."""
    from backend.integrations.antigravity.config import AntigravityConfigInstaller

    settings, db_manager, migration_runner, resource_monitor = _get_state(request)
    counts = db_manager.get_table_counts()
    snap = resource_monitor.snapshot(db_manager.get_database_size_bytes())
    mig = migration_runner.get_status()
    installer = AntigravityConfigInstaller()
    ws_cfg = installer.inspect_status("workspace")
    gl_cfg = installer.inspect_status("global")

    return {
        "counts": {
            "projects": counts.get("projects", 0),
            "files": counts.get("files", 0),
            "symbols": counts.get("code_symbols", 0),
            "memories": counts.get("memories", 0),
            "entities": counts.get("knowledge_entities", 0),
            "relationships": counts.get("knowledge_relationships", 0),
            "decisions": counts.get("decisions", 0),
            "issues": counts.get("issue_records", 0),
            "reports": counts.get("reports", 0),
            "context_packages": counts.get("context_packages", 0),
        },
        "mcp": {
            "workspace_installed": ws_cfg["neuron_installed"],
            "global_installed": gl_cfg["neuron_installed"],
        },
        "database": {
            "journal_mode": db_manager.get_journal_mode(),
            "integrity_ok": db_manager.check_integrity(),
            "schema_version": mig.current_version,
            "size_bytes": db_manager.get_database_size_bytes(),
        },
        "resources": {
            "cpu_percent": snap.cpu_percent,
            "process_cpu_percent": snap.process_cpu_percent,
            "memory_used_mb": snap.memory_used_mb,
            "memory_total_mb": snap.memory_total_mb,
            "memory_percent": snap.memory_percent,
            "process_memory_mb": snap.process_memory_mb,
            "disk_free_gb": snap.disk_free_gb,
        },
        "offline_mode": settings.offline_mode,
    }


@router.get("/events/recent")
def get_recent_live_events(request: Request, after_seq: int = 0, limit: int = 100) -> list[dict]:
    """Return recent structured live events from EventBus, filtered by user scope."""
    settings = getattr(request.app.state, "settings", None)
    is_prod = str(getattr(settings, "environment", "development")).lower() == "production"
    user_id: str | None = None if is_prod else "local"
    tenant_id = None
    if hasattr(request.state, "user") and request.state.user:
        uid = request.state.user.get("id")
        if uid:
            user_id = uid
            # TODO: Extract tenant_id from user profile when multi-tenant is implemented
    return request.app.state.event_bus.get_recent(
        after_seq=after_seq, 
        limit=min(limit, 250), 
        user_id=user_id,
        tenant_id=tenant_id
    )


@router.websocket("/events/ws")
async def live_events_websocket(websocket: WebSocket, after_seq: int = 0) -> None:
    """Stream real-time NEURON events to connected desktop windows."""
    # Authenticate WebSocket connection
    user = await authenticate_websocket(websocket, websocket.app.state.auth_service)
    if not user:
        return

    # Determine user and tenant identity for event isolation
    settings = getattr(websocket.app.state, "settings", None)
    is_prod = str(getattr(settings, "environment", "development")).lower() == "production"
    raw_uid = user.get("id") if user else None
    user_id = raw_uid if raw_uid and (raw_uid != "local" or not is_prod) else (None if is_prod else "local")
    tenant_id = None
    # TODO: Extract tenant_id from user profile when multi-tenant is implemented

    bus = websocket.app.state.event_bus
    await bus.connect(websocket, after_seq=after_seq, user_id=user_id, tenant_id=tenant_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        bus.disconnect(websocket)
    except Exception:
        bus.disconnect(websocket)


# --- Phase 7: Autonomous Monitoring, Insights, Health, Scheduler & Notifications ---


@router.get("/autonomous/projects/{project_id}/monitoring")
def get_project_monitoring(project_id: str, request: Request) -> dict:
    return request.app.state.monitor_engine.get_or_create_config(project_id)


@router.post("/autonomous/projects/{project_id}/monitoring")
def update_project_monitoring(
    project_id: str,
    payload: MonitoringUpdateRequest,
    request: Request,
) -> dict:
    return request.app.state.monitor_engine.set_monitoring_status(
        project_id, status=payload.status, interval_seconds=payload.interval_seconds
    )


@router.post("/autonomous/projects/{project_id}/check-changes")
def check_project_changes_now(project_id: str, request: Request) -> dict:
    return request.app.state.monitor_engine.check_project_changes(project_id, bypass_debounce=True)


@router.get("/autonomous/projects/{project_id}/changes")
def list_project_changes(project_id: str, request: Request, limit: int = 50) -> list[dict]:
    return request.app.state.monitor_engine.list_recent_changes(project_id, limit=min(limit, 200))


@router.get("/autonomous/projects/{project_id}/insights")
def list_project_insights(
    project_id: str,
    request: Request,
    refresh: bool = False,
    status: str | None = None,
) -> list[dict]:
    eng = request.app.state.insight_engine
    if refresh:
        return eng.generate_insights(project_id)
    return eng.list_insights(project_id, status=status)


@router.get("/autonomous/projects/{project_id}/health")
def get_project_health(project_id: str, request: Request) -> dict:
    return request.app.state.health_engine.compute_health(project_id)


@router.post("/autonomous/projects/{project_id}/maintain")
def run_project_maintenance(project_id: str, request: Request, sync: bool = True) -> dict:
    sched = request.app.state.scheduler
    if sync:
        return sched.run_maintenance_sync(project_id, trigger_source="api_manual")
    return sched.schedule_maintenance_async(project_id, trigger_source="api_async")


@router.get("/autonomous/jobs")
def list_maintenance_jobs(request: Request, project_id: str | None = None) -> list[dict]:
    return request.app.state.scheduler.list_jobs(project_id=project_id)


@router.post("/autonomous/jobs/{job_id}/cancel")
def cancel_maintenance_job(job_id: str, request: Request) -> dict:
    return request.app.state.scheduler.cancel_job(job_id)


@router.get("/autonomous/audit")
def list_autonomous_audit(request: Request, project_id: str | None = None, limit: int = 100) -> list[dict]:
    return request.app.state.permission_manager.list_audit_logs(project_id=project_id, limit=min(limit, 300))


@router.get("/notifications")
def list_notifications(request: Request, status: str | None = None) -> list[dict]:
    return request.app.state.scheduler.list_notifications(status=status)


@router.post("/notifications/{notification_id}/status")
def update_notification_status(
    notification_id: str,
    payload: NotificationUpdateRequest,
    request: Request,
) -> dict:
    return request.app.state.scheduler.update_notification_status(notification_id, status=payload.status)


# --- Phase 8: Living Neural World & CNN Model Lab ---


@router.get("/world/state")
def get_world_state(request: Request) -> dict:
    return request.app.state.world_engine.get_world_state()


@router.get("/world/agents")
def list_world_agents(request: Request) -> list[dict]:
    return request.app.state.world_engine.list_agents()


@router.get("/world/agents/{agent_id}")
def get_world_agent(agent_id: str, request: Request) -> dict:
    return request.app.state.world_engine.get_agent(agent_id)


@router.post("/world/agents/{agent_id}/pause")
def pause_world_agent(agent_id: str, request: Request) -> dict:
    return request.app.state.world_engine.pause_agent(agent_id)


@router.post("/world/agents/{agent_id}/resume")
def resume_world_agent(agent_id: str, request: Request) -> dict:
    return request.app.state.world_engine.resume_agent(agent_id)


@router.post("/world/agents/{agent_id}/command")
def command_world_agent(agent_id: str, payload: WorldAgentCommandRequest, request: Request) -> dict:
    return request.app.state.world_engine.command_agent(
        agent_id,
        action=payload.action,
        location_id=payload.location_id,
        objective=payload.objective,
        project_id=payload.project_id,
    )


@router.get("/world/tasks")
def list_world_tasks(request: Request, limit: int = 30) -> list[dict]:
    return request.app.state.world_engine.list_tasks(limit=min(limit, 100))


@router.post("/world/tasks", status_code=201)
def create_world_task(payload: WorldTaskCreateRequest, request: Request) -> dict:
    return request.app.state.world_engine.assign_task(
        objective=payload.objective, project_id=payload.project_id, sync=payload.sync
    )


@router.post("/world/tasks/{task_id}/cancel")
def cancel_world_task(task_id: str, request: Request) -> dict:
    return request.app.state.world_engine.cancel_task(task_id)


@router.get("/world/messages")
def list_world_messages(request: Request, task_id: str | None = None, limit: int = 60) -> list[dict]:
    return request.app.state.world_engine.list_messages(task_id=task_id, limit=min(limit, 200))


@router.get("/world/events")
def list_world_events(request: Request, limit: int = 60) -> list[dict]:
    return request.app.state.world_engine.list_events(limit=min(limit, 200))


@router.get("/world/neural/activity")
def get_world_neural_activity(request: Request) -> dict:
    return request.app.state.world_engine.get_neural_activity()


@router.get("/world/health")
def get_world_health(request: Request) -> dict:
    return request.app.state.world_engine.get_world_health()


@router.post("/world/simulation/pause")
def pause_world_simulation(request: Request) -> dict:
    return request.app.state.world_engine.pause_simulation()


@router.post("/world/simulation/resume")
def resume_world_simulation(request: Request) -> dict:
    return request.app.state.world_engine.resume_simulation()


@router.post("/world/simulation/reset")
def reset_world_simulation(request: Request) -> dict:
    return request.app.state.world_engine.reset_simulation()


@router.put("/world/settings")
def update_world_settings(payload: WorldSettingsUpdateRequest, request: Request) -> dict:
    return request.app.state.world_engine.update_settings(
        simulation_speed=payload.simulation_speed,
        quality_preset=payload.quality_preset,
        effects_enabled=payload.effects_enabled,
    )


@router.post("/world/cnn/inspect")
def inspect_world_cnn(payload: CNNInspectRequest) -> dict:
    from backend.world.cnn_lab import inspect_cnn_pipeline

    return inspect_cnn_pipeline(matrix=payload.matrix, label=payload.label)


# --- Phase 9: Collective Multi-Agent Intelligence & Director Mode ---


@router.get("/collective/capabilities")
def list_collective_capabilities(request: Request, agent_id: str | None = None) -> dict:
    return {"capabilities": request.app.state.collective_engine.capabilities.list_capabilities(agent_id=agent_id)}


@router.get("/collective/objectives")
def list_collective_objectives(request: Request, project_id: str | None = None, limit: int = 30) -> dict:
    return {"objectives": request.app.state.collective_engine.list_objectives(project_id=project_id, limit=limit)}


@router.post("/collective/objectives", status_code=201)
def create_collective_objective(payload: ObjectiveCreateRequest, request: Request) -> dict:
    return request.app.state.collective_engine.create_objective(
        objective_text=payload.objective_text,
        project_id=payload.project_id,
        execution_mode=payload.execution_mode,
        priority=payload.priority,
        permission_level=payload.permission_level,
        selected_agents=payload.selected_agents,
        auto_start=payload.auto_start,
    )


@router.get("/collective/objectives/{objective_id}")
def get_collective_objective(objective_id: str, request: Request) -> dict:
    return request.app.state.collective_engine.get_objective_detail(objective_id)


@router.post("/collective/objectives/{objective_id}/start")
def start_collective_objective(objective_id: str, request: Request) -> dict:
    return request.app.state.collective_engine.start_objective(objective_id)


@router.post("/collective/objectives/{objective_id}/pause")
def pause_collective_objective(objective_id: str, request: Request) -> dict:
    return request.app.state.collective_engine.pause_objective(objective_id)


@router.post("/collective/objectives/{objective_id}/resume")
def resume_collective_objective(objective_id: str, request: Request) -> dict:
    return request.app.state.collective_engine.resume_objective(objective_id)


@router.post("/collective/objectives/{objective_id}/cancel")
def cancel_collective_objective(objective_id: str, request: Request) -> dict:
    return request.app.state.collective_engine.cancel_objective(objective_id)


@router.get("/collective/approvals")
def list_collective_approvals(request: Request, objective_id: str | None = None) -> dict:
    return {"approvals": request.app.state.collective_engine.list_pending_approvals(objective_id=objective_id)}


@router.post("/collective/approvals/{approval_id}/decide")
def decide_collective_approval(approval_id: str, payload: ApprovalDecisionRequest, request: Request) -> dict:
    return request.app.state.collective_engine.decide_approval(
        approval_id=approval_id,
        approved=payload.approved,
        decided_by=payload.decided_by,
        resume=payload.resume,
    )


@router.post("/collective/conflicts/{conflict_id}/investigate")
def investigate_collective_conflict(conflict_id: str, request: Request) -> dict:
    return request.app.state.collective_engine.investigate_conflict(conflict_id)


@router.get("/collective/agents/{agent_id}/memory")
def list_collective_agent_memory(agent_id: str, request: Request, project_id: str | None = None, limit: int = 50) -> dict:
    return {
        "memories": request.app.state.collective_engine.agent_memory.list_agent_memories(
            agent_id=agent_id, project_id=project_id, limit=limit
        )
    }


# --- Phase 9.1: Living Digital Laboratory, Mac Twin, Voice, & Computer Control ---


@router.get("/lab/workstations")
def list_lab_workstations(request: Request) -> dict:
    return {"workstations": request.app.state.workstations.get_all_workstations()}


@router.post("/lab/twin/sync")
def sync_lab_digital_twin(request: Request) -> dict:
    return request.app.state.digital_twin.sync_digital_twin()


@router.get("/lab/graph")
def get_lab_neural_graph(
    request: Request,
    max_level: int = 2,
    entity_type: str | None = None,
    search: str | None = None,
    focus_entity_id: str | None = None,
    limit: int = 120,
) -> dict:
    return request.app.state.digital_twin.get_graph(
        max_level=max_level,
        entity_type=entity_type,
        search=search,
        focus_entity_id=focus_entity_id,
        limit=limit,
    )


@router.get("/lab/graph/entities/{entity_id}")
def get_lab_entity_detail(entity_id: str, request: Request) -> dict:
    return request.app.state.digital_twin.get_entity_detail(entity_id)


@router.get("/lab/sources")
def list_mac_sources(request: Request) -> dict:
    return {"sources": request.app.state.digital_twin.list_sources()}


@router.post("/lab/sources", status_code=201)
def register_mac_source(payload: MacSourceRegisterRequest, request: Request) -> dict:
    return request.app.state.digital_twin.register_source(
        source_type=payload.source_type,
        name=payload.name,
        path_or_identifier=payload.path_or_identifier,
        exclude_patterns=payload.exclude_patterns,
    )


@router.put("/lab/sources/{source_id}")
def update_mac_source(source_id: str, payload: MacSourceStatusRequest, request: Request) -> dict:
    return request.app.state.digital_twin.update_source_status(source_id, payload.status)


@router.get("/lab/monitoring")
def get_mac_monitoring_status(request: Request) -> dict:
    return request.app.state.digital_twin.get_monitoring_status()


@router.post("/lab/monitoring/{state}")
def set_mac_monitoring_state(state: str, request: Request) -> dict:
    if state not in ("active", "paused", "stopped"):
        raise ResourceNotFoundError(f"Unsupported monitoring state '{state}'")
    return request.app.state.digital_twin.set_monitoring_state(state)


@router.get("/lab/mac/metadata")
def get_mac_metadata(request: Request) -> dict:
    return {
        "applications": request.app.state.digital_twin.list_permitted_applications(),
        "processes": request.app.state.digital_twin.list_permitted_processes(),
    }


@router.get("/lab/voice/settings")
def get_voice_settings(request: Request) -> dict:
    return request.app.state.voice_service.get_settings()


@router.put("/lab/voice/settings")
def update_voice_settings(payload: VoiceSettingsRequest, request: Request) -> dict:
    return request.app.state.voice_service.update_settings(
        enabled=payload.enabled,
        rate_wpm=payload.rate_wpm,
        mute_agent_id=payload.mute_agent_id,
        muted=payload.muted,
        global_mute=payload.global_mute,
        captions_enabled=payload.captions_enabled,
        volume=payload.volume,
    )


@router.post("/collective/manager/status-report")
def generate_orion_manager_report(payload: ManagerReportRequest, request: Request) -> dict:
    report = request.app.state.collective_engine.generate_manager_status_report(query=payload.query)
    if payload.speak:
        voice_res = request.app.state.voice_service.speak_agent_message(
            agent_id="agent-orion",
            text=report["spoken_summary"],
            play_audio=True,
        )
        report["voice_playback"] = voice_res
    return report


@router.post("/lab/voice/speak")
def speak_agent_voice(payload: VoiceSpeakRequest, request: Request) -> dict:
    return request.app.state.voice_service.speak_agent_message(
        agent_id=payload.agent_id,
        text=payload.text,
        message_id=payload.message_id,
        play_audio=payload.play_audio,
    )


@router.get("/lab/voice/events")
def list_voice_events(request: Request) -> dict:
    return {"events": request.app.state.voice_service.list_voice_events()}


@router.get("/lab/commands")
def list_mac_commands(request: Request) -> dict:
    return {"commands": request.app.state.command_center.list_commands()}


@router.post("/lab/commands", status_code=201)
def submit_mac_command(payload: MacCommandRequest, request: Request) -> dict:
    return request.app.state.command_center.submit_command(
        raw_command=payload.command, auto_execute=payload.auto_execute
    )


@router.post("/lab/commands/{command_id}/control")
def control_mac_command(command_id: str, payload: MacCommandControlRequest, request: Request) -> dict:
    return request.app.state.command_center.control_command(command_id, payload.action)


@router.get("/lab/computer-control")
def get_computer_control_status(request: Request) -> dict:
    return request.app.state.computer_control.get_status()


@router.put("/lab/computer-control")
def toggle_computer_control(payload: ComputerControlToggleRequest, request: Request) -> dict:
    return request.app.state.computer_control.set_enabled(payload.enabled)


@router.post("/lab/computer-control/action")
def execute_computer_control_action(payload: ComputerActionExecuteRequest, request: Request) -> dict:
    return request.app.state.computer_control.execute_action(
        action_type=payload.action_type,
        target_app=payload.target_app,
        target_control=payload.target_control,
        payload=payload.payload,
        user_approved=payload.user_approved,
    )


@router.get("/org/overview")
def get_organization_overview(
    request: Request,
    employee_type: str | None = None,
    department: str | None = None,
) -> dict:
    return request.app.state.organization.get_organization_overview(
        employee_type=employee_type,
        department=department,
    )


@router.get("/org/employees")
def list_organization_employees(
    request: Request,
    employee_type: str | None = None,
    department: str | None = None,
) -> list[dict]:
    return request.app.state.organization.list_employees(
        employee_type=employee_type,
        department=department,
    )


@router.post("/org/employees/{employee_id}/action")
def run_organization_employee_action(
    employee_id: str,
    payload: EmployeeActionRequest,
    request: Request,
) -> dict:
    return request.app.state.organization.perform_employee_action(
        employee_id=employee_id,
        action=payload.action,
        project_id=payload.project_id,
        note=payload.note,
    )


@router.post("/org/reports/manager-status")
def generate_org_manager_status_report(payload: OrgManagerReportRequest, request: Request) -> dict:
    return request.app.state.organization.generate_manager_status_report(
        prompt_text=payload.prompt,
        speak=payload.speak,
    )


@router.get("/org/meetings")
def list_org_meetings(request: Request) -> list[dict]:
    return request.app.state.organization.list_meetings()


@router.post("/org/meetings", status_code=201)
def create_and_run_org_meeting(payload: OrgMeetingCreateRequest, request: Request) -> dict:
    return request.app.state.organization.create_and_run_meeting(
        title=payload.title,
        meeting_type=payload.meeting_type,
        called_by_id=payload.called_by_id,
        participant_ids=payload.participant_ids,
        agenda=payload.agenda,
    )


@router.get("/org/meetings/{meeting_id}")
def get_org_meeting(meeting_id: str, request: Request) -> dict:
    return request.app.state.organization.get_meeting(meeting_id)
