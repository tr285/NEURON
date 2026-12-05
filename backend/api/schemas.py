"""Pydantic schemas for NEURON Phase 1 API endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class DatabaseHealth(BaseModel):
    connected: bool
    journal_mode: str
    integrity_ok: bool
    schema_version: int
    size_bytes: int


class HealthResponse(BaseModel):
    status: Literal["healthy", "degraded"]
    service: str
    version: str
    environment: str
    offline_mode: bool
    timestamp: str
    database: DatabaseHealth


class SystemResourcesResponse(BaseModel):
    cpu_percent: float
    process_cpu_percent: float
    memory_used_mb: float
    memory_total_mb: float
    memory_percent: float
    process_memory_mb: float
    disk_free_gb: float
    disk_total_gb: float
    database_size_bytes: int
    uptime_seconds: float
    architecture: str
    os_version: str


class DatabaseOverviewResponse(BaseModel):
    journal_mode: str
    integrity_ok: bool
    schema_version: int
    applied_migrations: list[int]
    pending_migrations: list[int]
    database_size_bytes: int
    table_counts: dict[str, int]


class SettingItem(BaseModel):
    key: str
    value: str
    value_type: Literal["string", "number", "boolean", "json"]
    description: str
    updated_at: str


class SettingUpdateRequest(BaseModel):
    value: str = Field(..., min_length=1, max_length=4096)


class OverviewResponse(BaseModel):
    health: HealthResponse
    resources: SystemResourcesResponse
    database: DatabaseOverviewResponse


# --- Phase 2: File Intelligence Engine Schemas ---


class ProjectRegisterRequest(BaseModel):
    root_path: str = Field(..., min_length=1, max_length=2048)
    name: str | None = Field(default=None, max_length=200)
    description: str = Field(default="", max_length=1000)


class ProjectSummaryItem(BaseModel):
    id: str
    name: str
    slug: str
    root_path: str
    description: str
    status: Literal["active", "paused", "archived"]
    primary_language: str | None
    last_indexed_at: str | None
    created_at: str
    updated_at: str
    file_count: int
    total_size_bytes: int
    error_count: int
    latest_job_status: str | None


class ProjectDetailResponse(ProjectSummaryItem):
    languages: dict[str, int]
    symbol_count: int


class IndexTriggerRequest(BaseModel):
    force_reindex: bool = False
    sync: bool = False


class IndexingJobResponse(BaseModel):
    id: str
    project_id: str
    status: Literal["queued", "running", "completed", "failed", "cancelled"]
    total_files: int
    processed_files: int
    new_files: int
    modified_files: int
    unchanged_files: int
    deleted_files: int
    renamed_files: int
    error_count: int
    error_message: str | None
    started_at: str | None
    completed_at: str | None
    created_at: str
    updated_at: str


class IndexedFileItem(BaseModel):
    id: str
    project_id: str
    relative_path: str
    extension: str
    language: str | None
    size_bytes: int
    last_modified_at: str | None
    indexed_at: str | None
    mime_type: str | None
    encoding: str | None
    classification: str
    indexing_status: str
    secret_detected: int
    parse_error: str | None
    summary: str


class IndexingErrorItem(BaseModel):
    id: str
    project_id: str
    job_id: str | None
    file_path: str
    error_type: str
    message: str
    created_at: str


class FileSearchHit(BaseModel):
    id: str
    project_id: str
    relative_path: str
    language: str | None
    summary: str
    indexing_status: str


# --- Phase 3: Persistent Memory & Knowledge Graph Schemas ---


class MemorySourceInput(BaseModel):
    source_type: Literal["project", "file", "symbol", "decision", "issue", "job", "user"] = "user"
    source_id: str | None = None
    source_path: str | None = None
    line_number: int | None = None
    file_content_hash: str | None = None
    evidence_excerpt: str = ""


class MemoryCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    content: str = Field(..., min_length=1, max_length=20000)
    project_id: str | None = None
    category: Literal["project", "file", "decision", "error_solution", "history", "user_approved"] = "user_approved"
    memory_type: Literal["note", "fact", "insight", "context", "snippet", "preference"] = "note"
    source: str = "user"
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    tags: list[str] = Field(default_factory=list)
    is_pinned: bool = False
    sources: list[MemorySourceInput] = Field(default_factory=list)


class MemoryUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    content: str | None = Field(default=None, min_length=1, max_length=20000)
    lifecycle_status: Literal["active", "outdated", "superseded", "archived", "deleted"] | None = None
    importance: float | None = Field(default=None, ge=0.0, le=1.0)
    is_pinned: bool | None = None
    tags: list[str] | None = None
    change_reason: str = "user_update"


class DecisionCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    context: str = Field(..., min_length=1, max_length=10000)
    decision: str = Field(..., min_length=1, max_length=10000)
    project_id: str | None = None
    reason: str = ""
    consequences: str = ""
    alternatives: list[str] = Field(default_factory=list)
    affected_components: list[str] = Field(default_factory=list)
    source_refs: list[str] = Field(default_factory=list)
    status: Literal["proposed", "accepted", "deprecated", "superseded"] = "accepted"
    superseded_decision_id: str | None = None


class IssueCreateRequest(BaseModel):
    project_id: str
    title: str = Field(..., min_length=1, max_length=300)
    description: str = Field(..., min_length=1, max_length=10000)
    category: str = "bug"
    related_files: list[str] = Field(default_factory=list)
    solution: str = ""
    verified: bool = False
    source_evidence: str = ""


class GraphNodeCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=300)
    entity_type: str = Field(..., min_length=1, max_length=64)
    project_id: str | None = None
    canonical_key: str | None = None
    description: str = ""
    source_ref: str = ""


class GraphEdgeCreateRequest(BaseModel):
    source_entity_id: str
    target_entity_id: str
    relationship_type: str = Field(..., min_length=1, max_length=64)
    source_evidence: str = Field(..., min_length=1, max_length=1000)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    verification_status: Literal["verified", "inferred", "unverified"] = "verified"


# --- Phase 4: Cognitive Intelligence & Reports Schemas ---


class ClassifyIntentRequest(BaseModel):
    task: str = Field(..., min_length=1, max_length=4000)
    project_id: str | None = None


class PrepareContextRequest(BaseModel):
    task: str = Field(..., min_length=1, max_length=4000)
    project_id: str | None = None
    context_budget: int = Field(default=4000, ge=256, le=32000)
    use_cache: bool = True


class GenerateReportRequest(BaseModel):
    project_id: str
    report_type: Literal[
        "project_overview",
        "architecture_analysis",
        "codebase_analysis",
        "dependency_analysis",
        "technical_debt_analysis",
        "error_analysis",
        "security_observations",
        "development_progress",
        "change_summaries",
        "project_handover",
    ] = "project_overview"
    format: Literal["markdown", "html", "json"] = "markdown"


class CacheInvalidateRequest(BaseModel):
    project_id: str | None = None


class AntigravityConfigRequest(BaseModel):
    scope: Literal["workspace", "global"] = "workspace"


# --- Phase 7: Autonomous Intelligence & Notifications ---


class MonitoringUpdateRequest(BaseModel):
    status: Literal["active", "paused"] = "active"
    interval_seconds: int | None = Field(default=None, ge=5, le=86400)


class NotificationUpdateRequest(BaseModel):
    status: Literal["unread", "read", "dismissed", "snoozed"]


# --- Phase 8: Living Neural World & CNN Lab ---


class WorldTaskCreateRequest(BaseModel):
    objective: str = Field(..., min_length=1, max_length=2000)
    project_id: str | None = None
    sync: bool = True


class WorldSettingsUpdateRequest(BaseModel):
    simulation_speed: float | None = Field(default=None, ge=0.25, le=3.0)
    quality_preset: Literal["low", "balanced", "medium", "high", "cinematic"] | None = None
    effects_enabled: bool | None = None


class WorldAgentCommandRequest(BaseModel):
    action: Literal["move", "return_home", "interact", "assign_task"]
    location_id: str | None = None
    objective: str | None = Field(default=None, max_length=2000)
    project_id: str | None = None


class CNNInspectRequest(BaseModel):
    matrix: list[list[float]] | None = None
    label: str = "demonstration_pattern"


# --- Phase 9: Collective Multi-Agent Intelligence & Director Mode ---


class ObjectiveCreateRequest(BaseModel):
    objective_text: str = Field(..., min_length=1, max_length=3000)
    project_id: str | None = None
    execution_mode: Literal["supervised", "collaborative", "autonomous_readonly"] = "supervised"
    priority: Literal["low", "normal", "high", "critical"] = "normal"
    permission_level: int = Field(default=2, ge=1, le=4)
    selected_agents: list[str] | None = None
    auto_start: bool = True


class ApprovalDecisionRequest(BaseModel):
    approved: bool
    decided_by: str = "human_director"
    resume: bool = True


# --- Phase 9.1: Living Digital Laboratory, Mac Twin, Voice, & Computer Control ---


class MacSourceRegisterRequest(BaseModel):
    source_type: Literal["directory", "project", "application", "service"] = "directory"
    name: str = Field(..., min_length=1, max_length=200)
    path_or_identifier: str = Field(..., min_length=1, max_length=1000)
    exclude_patterns: list[str] = Field(default_factory=list)


class MacSourceStatusRequest(BaseModel):
    status: Literal["authorized", "paused", "revoked"]


class VoiceSettingsRequest(BaseModel):
    enabled: bool | None = None
    rate_wpm: int | None = Field(default=None, ge=110, le=300)
    mute_agent_id: str | None = None
    muted: bool | None = None
    global_mute: bool | None = None
    captions_enabled: bool | None = None
    volume: float | None = Field(default=None, ge=0.0, le=1.0)


class ManagerReportRequest(BaseModel):
    query: str = "Give me the current laboratory status report"
    speak: bool = False


class VoiceSpeakRequest(BaseModel):
    agent_id: str
    text: str = Field(..., min_length=1, max_length=500)
    message_id: str | None = None
    play_audio: bool = False


class MacCommandRequest(BaseModel):
    command: str = Field(..., min_length=1, max_length=1000)
    auto_execute: bool = True


class MacCommandControlRequest(BaseModel):
    action: Literal["next", "skip", "retry", "pause", "resume", "cancel", "approve", "reject"]


class ComputerControlToggleRequest(BaseModel):
    enabled: bool


class ComputerActionExecuteRequest(BaseModel):
    action_type: Literal["click", "select", "type", "scroll", "navigate", "verify"]
    target_app: str = "NEURON"
    target_control: str = ""
    payload: dict = Field(default_factory=dict)
    user_approved: bool = False


class EmployeeActionRequest(BaseModel):
    action: Literal["work", "idle", "complete", "review"] = "work"
    project_id: str | None = None
    note: str = ""


class OrgManagerReportRequest(BaseModel):
    prompt: str = "Yash, give me the organization status."
    speak: bool = False


class OrgMeetingCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    meeting_type: Literal["operations", "executive", "technical", "recruitment"] = "operations"
    called_by_id: str = "emp-yash"
    participant_ids: list[str] = Field(default_factory=lambda: ["emp-yash", "emp-vaishu", "emp-shrushti", "emp-harshal"])
    agenda: str = ""
