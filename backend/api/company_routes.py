"""FastAPI routes for NEURON Project TITAN X — 120-Employee Autonomous Virtual AI Company."""

from __future__ import annotations

from typing import Any

import asyncio

from fastapi import APIRouter, Cookie, Header, HTTPException, Request
from pydantic import BaseModel, Field

from backend.auth.service import AuthError
from backend.cognitive.model_discovery import discover_free_models
from backend.company.employee_model_service import EmployeeModelService
from backend.company.workforce_engine import TaskType, TaskStatus
from backend.core.exceptions import NeuronError, ResourceNotFoundError

router = APIRouter(prefix="/api/v1/company", tags=["company"])


LOCAL_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost", "testclient", ""})


def _resolve_user_scope(
    request: Request,
    authorization: str | None = None,
    neuron_session: str | None = None,
) -> str:
    tok: str | None = None
    if authorization and authorization.lower().startswith("bearer "):
        tok = authorization[7:].strip()
    elif neuron_session:
        tok = neuron_session.strip()
    if not tok:
        settings = getattr(request.app.state, "settings", None)
        env = str(getattr(settings, "environment", "development")).lower()
        client_host = request.client.host if request.client else ""
        if env == "production" or client_host not in LOCAL_LOOPBACK_HOSTS:
            raise HTTPException(
                status_code=401,
                detail="Authentication required for production or remote company API access.",
            )
        return "default"
    try:
        user = request.app.state.auth_service.authenticate_token(tok)
        return str(user["id"])
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


class CompanyObjectiveRequest(BaseModel):
    objective: str = Field(..., min_length=1, max_length=3000)
    title: str | None = Field(default=None, max_length=120)
    project_id: str | None = None
    execute_now: bool = True
    preferred_provider: str | None = None
    preferred_model: str | None = None
    mode: str = "company"  # company | specialist
    auto_learn: bool = True


class CompanyCommandRequest(BaseModel):
    command: str = Field(..., min_length=1, max_length=3000)
    title: str | None = Field(default=None, max_length=120)
    project_id: str | None = None
    preferred_provider: str | None = None
    preferred_model: str | None = None
    mode: str = "specialist"  # specialist | company
    auto_learn: bool = True


class CompanyMessageRequest(BaseModel):
    channel_id: str
    sender_id: str
    receiver_id: str | None = None
    purpose: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1, max_length=4000)
    task_id: str | None = None


class CeoMeetingRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    agenda: str = Field(..., min_length=1, max_length=1000)


class CompanyMeetingRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    agenda: str = Field(..., min_length=1, max_length=1000)
    department_id: str | None = None
    floor_number: int | None = Field(default=None, ge=0, le=10)
    duration_seconds: int = Field(default=120, ge=15, le=600)


class AssignEmployeeTaskRequest(BaseModel):
    task: str = Field(..., min_length=1, max_length=3000)
    title: str | None = Field(default=None, max_length=120)
    project_id: str | None = None
    execute_async: bool = False
    preferred_provider: str | None = None
    preferred_model: str | None = None
    auto_learn: bool = True


class LearningRecordRequest(BaseModel):
    scope: str
    scope_id: str
    source_type: str = "verified_outcome"
    title: str = Field(..., min_length=1, max_length=200)
    lesson_content: str = Field(..., min_length=1, max_length=4000)
    trusted: bool = True
    provenance: dict[str, Any] = Field(default_factory=dict)


class LessonCorrectRequest(BaseModel):
    lesson_content: str = Field(..., min_length=1, max_length=4000)


class ProposalCreateRequest(BaseModel):
    employee_id: str
    proposed_instruction: str = Field(..., min_length=1, max_length=1500)
    rationale: str = Field(..., min_length=1, max_length=1000)


class ProposalReviewRequest(BaseModel):
    approved: bool
    reviewed_by: str = "super_admin"


class VoiceSpeakCompanyRequest(BaseModel):
    employee_id: str
    text: str = Field(..., min_length=1, max_length=500)
    priority_category: str = "ceo_user"
    play_audio: bool = True


class TrainAgentRequest(BaseModel):
    preferred_provider: str | None = None
    preferred_model: str | None = None
    custom_scenario: str | None = Field(default=None, max_length=2000)
    use_llm: bool = True
    apply_playbook: bool = True


class TrainBatchRequest(BaseModel):
    preferred_provider: str | None = None
    preferred_model: str | None = None
    use_llm: bool = False
    apply_playbook: bool = True
    limit: int = Field(default=120, ge=1, le=120)


@router.get("/dashboard")
def get_company_dashboard(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    active_meetings = request.app.state.company_comms.list_active_meetings(user_scope=scope)
    metrics = request.app.state.company_registry.get_dashboard_metrics(user_scope=scope)
    metrics["departments"] = request.app.state.company_registry.list_departments(user_scope=scope)
    metrics["floors"] = request.app.state.company_registry.list_floors(user_scope=scope)
    metrics["voice"] = request.app.state.voice_service.get_settings()
    metrics["active_meetings"] = active_meetings
    return metrics


@router.get("/floors")
def list_company_floors(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_registry.list_floors(user_scope=scope)


@router.get("/floors/{floor_number}")
def get_company_floor(
    floor_number: int,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_registry.get_floor(floor_number, user_scope=scope)


@router.get("/departments")
def list_company_departments(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_registry.list_departments(user_scope=scope)


@router.get("/employees")
def list_company_employees(
    request: Request,
    department_id: str | None = None,
    floor_number: int | None = None,
    status: str | None = None,
    q: str | None = None,
    limit: int = 120,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_registry.list_employees(
        user_scope=scope,
        department_id=department_id,
        floor_number=floor_number,
        status=status,
        q=q,
        limit=limit,
    )


@router.get("/employees/{emp_id}")
def get_company_employee(
    emp_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_registry.get_employee(emp_id, user_scope=scope)


@router.post("/employees/{emp_id}/pause")
def pause_company_employee(
    emp_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    res = request.app.state.company_registry.set_employee_pause(emp_id, True, user_scope=scope)
    bus = getattr(request.app.state, "event_bus", None)
    if bus:
        bus.emit(
            event_type="company_employee_status",
            source_entity=emp_id,
            metadata={"employee_id": emp_id, "is_paused": 1, "status": "paused"},
            emitting_user_id="local" if scope == "default" else scope,
        )
    audit_logger = getattr(request.app.state, "audit_logger", None)
    if audit_logger:
        from backend.autonomous.audit_logger import AuditEventType, AuditSeverity
        audit_logger.log_event(
            event_type=AuditEventType.SECURITY_ALERT,
            severity=AuditSeverity.INFO,
            employee_id=emp_id,
            outcome="success",
            payload={"employee_id": emp_id, "is_paused": True},
        )
    return res


@router.post("/employees/{emp_id}/resume")
def resume_company_employee(
    emp_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    res = request.app.state.company_registry.set_employee_pause(emp_id, False, user_scope=scope)
    bus = getattr(request.app.state, "event_bus", None)
    if bus:
        bus.emit(
            event_type="company_employee_status",
            source_entity=emp_id,
            metadata={"employee_id": emp_id, "is_paused": 0, "status": res.get("status", "idle")},
            emitting_user_id="local" if scope == "default" else scope,
        )
    audit_logger = getattr(request.app.state, "audit_logger", None)
    if audit_logger:
        from backend.autonomous.audit_logger import AuditEventType, AuditSeverity
        audit_logger.log_event(
            event_type=AuditEventType.SECURITY_ALERT,
            severity=AuditSeverity.INFO,
            employee_id=emp_id,
            outcome="success",
            payload={"employee_id": emp_id, "is_paused": False},
        )
    return res


@router.post("/employees/{emp_id}/assign", status_code=201)
def assign_task_to_company_employee(
    emp_id: str,
    payload: AssignEmployeeTaskRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    try:
        return request.app.state.company_orchestrator.assign_employee_task(
            employee_id=emp_id,
            task_description=payload.task,
            user_scope=scope,
            project_id=payload.project_id,
            title=payload.title,
            execute_async=payload.execute_async,
            preferred_provider=payload.preferred_provider,
            preferred_model=payload.preferred_model,
            auto_learn=payload.auto_learn,
        )
    except NeuronError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/org-chart")
def get_company_org_chart(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_registry.get_org_chart(user_scope=scope)


@router.post("/objectives", status_code=201)
def create_company_objective(
    payload: CompanyObjectiveRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_orchestrator.create_and_run_objective(
        objective=payload.objective,
        user_scope=scope,
        project_id=payload.project_id,
        title=payload.title,
        execute_now=payload.execute_now,
        preferred_provider=payload.preferred_provider,
        preferred_model=payload.preferred_model,
        mode=payload.mode,
        auto_learn=payload.auto_learn,
    )


@router.post("/command", status_code=201)
def run_company_autonomous_command(
    payload: CompanyCommandRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """One-command autonomous execution with Hugging Face / configured LLM and automatic self-learning."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_orchestrator.create_and_run_objective(
        objective=payload.command,
        user_scope=scope,
        project_id=payload.project_id,
        title=payload.title,
        execute_now=True,
        preferred_provider=payload.preferred_provider,
        preferred_model=payload.preferred_model,
        mode=payload.mode,
        auto_learn=payload.auto_learn,
    )


@router.get("/projects")
def list_company_projects(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_orchestrator.list_projects(user_scope=scope)


@router.get("/projects/{cproj_id}")
def get_company_project(
    cproj_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_orchestrator.get_project_detail(cproj_id, user_scope=scope)


@router.post("/tasks/{task_id}/approve")
def approve_company_task(
    task_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_orchestrator.approve_task(task_id, user_scope=scope)


@router.post("/tasks/{task_id}/cancel")
def cancel_company_task(
    task_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_orchestrator.cancel_task(task_id, user_scope=scope)


@router.get("/channels")
def list_company_channels(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_comms.list_channels(user_scope=scope)


@router.get("/messages")
def list_company_messages(
    request: Request,
    channel_id: str | None = None,
    limit: int = 80,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_comms.list_messages(user_scope=scope, channel_id=channel_id, limit=limit)


@router.post("/messages", status_code=201)
def post_company_message(
    payload: CompanyMessageRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    try:
        return request.app.state.company_comms.post_message(
            channel_id=payload.channel_id,
            sender_id=payload.sender_id,
            receiver_id=payload.receiver_id,
            purpose=payload.purpose,
            content=payload.content,
            task_id=payload.task_id,
            user_scope=scope,
        )
    except NeuronError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/meetings/all-hands", status_code=201)
def hold_ceo_all_hands_meeting(
    payload: CeoMeetingRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_comms.convene_meeting(
        title=payload.title,
        agenda=payload.agenda,
        department_id="dept-executive",
        floor_number=10,
        user_scope=scope,
    )


@router.get("/meetings/active")
def list_active_company_meetings(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_comms.list_active_meetings(user_scope=scope)


@router.post("/meetings", status_code=201)
def convene_company_meeting(
    payload: CompanyMeetingRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    try:
        return request.app.state.company_comms.convene_meeting(
            title=payload.title,
            agenda=payload.agenda,
            department_id=payload.department_id,
            floor_number=payload.floor_number,
            duration_seconds=payload.duration_seconds,
            user_scope=scope,
        )
    except NeuronError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/meetings/{meeting_id}/end")
def end_company_meeting(
    meeting_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    try:
        return request.app.state.company_comms.end_meeting(meeting_id, user_scope=scope)
    except NeuronError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/learning")
def list_learning_records(
    request: Request,
    scope_type: str | None = None,
    scope_id: str | None = None,
    include_rejected: bool = False,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_learning.retrieve_lessons(
        user_scope=user_scope,
        scope=scope_type,
        scope_id=scope_id,
        include_rejected=include_rejected,
    )


@router.post("/learning", status_code=201)
def record_learning(
    payload: LearningRecordRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_learning.observe_and_record(
        scope=payload.scope,
        scope_id=payload.scope_id,
        source_type=payload.source_type,
        title=payload.title,
        lesson_content=payload.lesson_content,
        trusted=payload.trusted,
        provenance=payload.provenance,
        user_scope=user_scope,
    )


@router.put("/learning/{lesson_id}")
def correct_learning_record(
    lesson_id: str,
    payload: LessonCorrectRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_learning.correct_lesson(lesson_id, payload.lesson_content, user_scope=user_scope)


@router.delete("/learning/{lesson_id}")
def delete_learning_record(
    lesson_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_learning.delete_lesson(lesson_id, user_scope=user_scope)


@router.get("/learning/proposals")
def list_instruction_proposals(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_learning.list_proposals(user_scope=user_scope)


@router.post("/learning/proposals", status_code=201)
def create_instruction_proposal(
    payload: ProposalCreateRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_learning.propose_instruction_change(
        employee_id=payload.employee_id,
        proposed_instruction=payload.proposed_instruction,
        rationale=payload.rationale,
        user_scope=user_scope,
    )


@router.post("/learning/proposals/{proposal_id}/review")
def review_instruction_proposal(
    proposal_id: str,
    payload: ProposalReviewRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_learning.review_instruction_proposal(
        proposal_id=proposal_id,
        approved=payload.approved,
        reviewed_by=payload.reviewed_by,
        user_scope=user_scope,
    )


@router.post("/voice/speak")
def company_voice_speak(payload: VoiceSpeakCompanyRequest, request: Request) -> dict[str, Any]:
    return request.app.state.voice_service.speak_agent_message(
        agent_id=payload.employee_id,
        text=payload.text,
        play_audio=payload.play_audio,
        priority_category=payload.priority_category,
    )


@router.post("/voice/interrupt")
def company_voice_interrupt(request: Request) -> dict[str, Any]:
    return request.app.state.voice_service.interrupt()


@router.get("/audit-logs")
def list_company_audit_logs(
    request: Request,
    limit: int = 60,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_orchestrator.list_audit_logs(user_scope=user_scope, limit=limit)


@router.get("/training/status")
def get_company_training_status(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_training.get_training_status(user_scope=user_scope)


@router.post("/training/employee/{emp_id}")
def train_single_company_employee(
    emp_id: str,
    payload: TrainAgentRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_training.train_employee(
        employee_id=emp_id,
        user_scope=user_scope,
        preferred_provider=payload.preferred_provider,
        preferred_model=payload.preferred_model,
        custom_scenario=payload.custom_scenario,
        use_llm=payload.use_llm,
        apply_playbook=payload.apply_playbook,
    )


@router.post("/training/department/{dept_id}")
def train_company_department(
    dept_id: str,
    payload: TrainBatchRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_training.train_department(
        department_id=dept_id,
        user_scope=user_scope,
        preferred_provider=payload.preferred_provider,
        preferred_model=payload.preferred_model,
        use_llm=payload.use_llm,
        apply_playbook=payload.apply_playbook,
        limit=min(payload.limit, 10),
    )


@router.post("/training/all")
def train_all_company_employees(
    payload: TrainBatchRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_training.train_all_employees(
        user_scope=user_scope,
        preferred_provider=payload.preferred_provider,
        preferred_model=payload.preferred_model,
        use_llm=payload.use_llm,
        apply_playbook=payload.apply_playbook,
        limit=payload.limit,
    )


@router.post("/training/export-sft")
def export_company_sft_dataset(
    request: Request,
    min_score: int = 80,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user_scope = _resolve_user_scope(request, authorization, neuron_session)
    return request.app.state.company_training.export_sft_dataset(
        user_scope=user_scope,
        min_score=min_score,
    )


@router.get("/living-world/activity")
def get_living_world_activity(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Get real-time work activity for Living World 3D visualization."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    bridge = getattr(request.app.state, "living_world_bridge", None)
    if bridge:
        return bridge.get_visual_state()

    # Fallback to simulated data
    from backend.company.catalog import COMPANY_DEPARTMENTS
    from backend.autonomous.living_world_bridge import get_simulated_activity

    depts = request.app.state.company_registry.list_departments(user_scope=scope)
    return get_simulated_activity(depts)


@router.get("/living-world/floor/{floor_number}")
def get_living_world_floor_activity(
    floor_number: int,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Get activity for a specific floor."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    bridge = getattr(request.app.state, "living_world_bridge", None)
    if bridge:
        return bridge.get_floor_activity(floor_number)

    from backend.company.catalog import COMPANY_DEPARTMENTS
    depts = request.app.state.company_registry.list_departments(user_scope=scope)
    floor_depts = [d for d in depts if d.get("floor_number") == floor_number]
    from backend.autonomous.living_world_bridge import get_simulated_activity
    simulated = get_simulated_activity(floor_depts)
    return {
        "floor_number": floor_number,
        "departments": {k: {
            "department_id": k,
            "active_employees": v["active_employees"],
            "total_employees": v["total_employees"],
            "build_status": v["build_status"],
            "test_status": v["test_status"],
            "deploy_status": v["deploy_status"],
            "security_alerts": v["security_alerts"],
        } for k, v in simulated.items()},
    }


# Audit Logger Endpoints
@router.get("/audit/events")
def get_audit_events(
    request: Request,
    employee_id: str | None = None,
    department_id: str | None = None,
    project_id: str | None = None,
    event_type: str | None = None,
    severity: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    limit: int = 100,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Query audit events with filters."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    audit_logger = getattr(request.app.state, "audit_logger", None)
    if not audit_logger:
        return {"events": [], "total": 0}

    from backend.autonomous.audit_logger import AuditEventType, AuditSeverity

    event_type_enum = None
    if event_type:
        try:
            event_type_enum = AuditEventType(event_type)
        except ValueError:
            event_type_enum = None  # Invalid event type -> return no matches
    severity_enum = None
    if severity:
        try:
            severity_enum = AuditSeverity(severity)
        except ValueError:
            severity_enum = None

    events = audit_logger.get_events(
        employee_id=employee_id,
        department_id=department_id,
        project_id=project_id,
        event_type=event_type_enum,
        severity=severity_enum,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )

    return {
        "events": [{
            "event_id": e.event_id,
            "event_type": e.event_type.value,
            "severity": e.severity.value,
            "timestamp": e.timestamp,
            "employee_id": e.employee_id,
            "department_id": e.department_id,
            "project_id": e.project_id,
            "task_id": e.task_id,
            "correlation_id": e.correlation_id,
            "payload": e.payload,
            "duration_ms": e.duration_ms,
            "outcome": e.outcome,
            "metadata": e.metadata,
        } for e in events],
        "total": len(events),
    }


@router.get("/audit/summary")
def get_audit_summary(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Get audit summary statistics."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    audit_logger = getattr(request.app.state, "audit_logger", None)
    if not audit_logger:
        return {"total_events": 0}

    return audit_logger.get_audit_summary()


@router.get("/audit/employee/{employee_id}/metrics")
def get_employee_audit_metrics(
    employee_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Get performance metrics for an employee."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    audit_logger = getattr(request.app.state, "audit_logger", None)
    if not audit_logger:
        return {}

    metrics = audit_logger.get_employee_metrics(employee_id)
    if not metrics:
        return {}

    return {
        "employee_id": metrics.employee_id,
        "department_id": metrics.department_id,
        "period_start": metrics.period_start,
        "period_end": metrics.period_end,
        "tasks_completed": metrics.tasks_completed,
        "tasks_failed": metrics.tasks_failed,
        "total_duration_ms": metrics.total_duration_ms,
        "tools_invoked": metrics.tools_invoked,
        "tools_failed": metrics.tools_failed,
        "plans_executed": metrics.plans_executed,
        "plans_failed": metrics.plans_failed,
        "avg_task_duration_ms": metrics.avg_task_duration_ms,
        "success_rate": metrics.success_rate,
        "skill_verifications": metrics.skill_verifications,
        "security_incidents": metrics.security_incidents,
        "approvals_requested": metrics.approvals_requested,
        "approvals_granted": metrics.approvals_granted,
    }


@router.get("/audit/department/{department_id}/metrics")
def get_department_audit_metrics(
    department_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Get performance metrics for a department."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    audit_logger = getattr(request.app.state, "audit_logger", None)
    if not audit_logger:
        return {}

    metrics = audit_logger.get_department_metrics(department_id)
    if not metrics:
        return {}

    return {
        "department_id": metrics.department_id,
        "period_start": metrics.period_start,
        "period_end": metrics.period_end,
        "total_employees": metrics.total_employees,
        "active_employees": metrics.active_employees,
        "tasks_completed": metrics.tasks_completed,
        "tasks_failed": metrics.tasks_failed,
        "projects_completed": metrics.projects_completed,
        "projects_active": metrics.projects_active,
        "avg_task_duration_ms": metrics.avg_task_duration_ms,
        "department_success_rate": metrics.department_success_rate,
        "tool_usage": metrics.tool_usage,
        "top_performers": metrics.top_performers,
    }


@router.get("/audit/export")
def export_audit_trail(
    request: Request,
    format: str = "json",
    employee_id: str | None = None,
    department_id: str | None = None,
    project_id: str | None = None,
    event_type: str | None = None,
    severity: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    limit: int = 1000,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Export audit trail in specified format."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    audit_logger = getattr(request.app.state, "audit_logger", None)
    if not audit_logger:
        return {"data": ""}

    from backend.autonomous.audit_logger import AuditEventType, AuditSeverity

    filters = {
        "employee_id": employee_id,
        "department_id": department_id,
        "project_id": project_id,
        "event_type": AuditEventType(event_type) if event_type else None,
        "severity": AuditSeverity(severity) if severity else None,
        "start_time": start_time,
        "end_time": end_time,
        "limit": limit,
    }

    data = audit_logger.export_audit_trail(format=format, filters=filters)
    return {"data": data, "format": format}


# --------------------------------------------------------------------------- Workforce Engine routes (TITAN X 120 employees)

class WorkforceActivateRequest(BaseModel):
    user_scope: str = "default"


@router.post("/workforce/activate")
def activate_workforce(
    payload: WorkforceActivateRequest,
    request: Request,
) -> dict[str, Any]:
    """Assign verified free models to all 120 employees and mark them ready.

    Does not recreate or duplicate employees. Reads the existing registry.
    """
    ems: EmployeeModelService = request.app.state.employee_model_service
    emps = request.app.state.company_registry.list_employees(
        user_scope=payload.user_scope, limit=120
    )
    configured = 0
    errors: list[str] = []
    for e in emps:
        try:
            ems.assign_employee(
                employee_id=str(e["id"]),
                user_scope=payload.user_scope,
                is_active=True,
            )
            configured += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{e['id']}: {exc}")
    return {
        "status": "activated" if configured == len(emps) else "partial",
        "employees_total": len(emps),
        "configured": configured,
        "errors": errors,
    }


class EmployeeTaskRequest(BaseModel):
    assigned_employee_id: str
    title: str = Field(..., min_length=1, max_length=300)
    description: str = Field(..., min_length=1, max_length=3000)
    project_id: str | None = None
    task_type: str = Field(default="inference", pattern="^(inference|deterministic|collaboration)$")
    priority: int = Field(default=5, ge=0, le=10)
    depends_on: list[str] = Field(default_factory=list)
    preferred_model_id: str | None = None
    require_approval: bool = False


class EmployeeModelAssignRequest(BaseModel):
    employee_id: str
    primary_model_id: str | None = None
    fallback_model_id: str | None = None
    role_category: str | None = None
    task_permissions: list[str] = Field(default_factory=list)
    is_active: bool = True


@router.get("/workforce/employees/{emp_id}/model")
def get_employee_model(
    emp_id: str,
    request: Request,
    user_scope: str = "default",
) -> dict[str, Any]:
    ems: EmployeeModelService = request.app.state.employee_model_service
    try:
        assign = ems.get_assignment(emp_id, user_scope=user_scope)
        return assign.to_dict()
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/workforce/employees/{emp_id}/model")
def set_employee_model(
    emp_id: str,
    payload: EmployeeModelAssignRequest,
    request: Request,
    user_scope: str = "default",
) -> dict[str, Any]:
    ems: EmployeeModelService = request.app.state.employee_model_service
    try:
        assign = ems.assign_employee(
            employee_id=emp_id,
            user_scope=user_scope,
            primary_model_id=payload.primary_model_id,
            fallback_model_id=payload.fallback_model_id,
            role_category=payload.role_category,
            task_permissions=payload.task_permissions,
            is_active=payload.is_active,
        )
        return assign.to_dict()
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NeuronError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

@router.post("/workforce/tasks", status_code=201)
def dispatch_workforce_task(
    payload: EmployeeTaskRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    engine = request.app.state.workforce_engine
    try:
        task_type = TaskType(payload.task_type)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid task_type.")
    result = asyncio_run(engine.dispatch_task(
        user_scope=scope,
        assigned_employee_id=payload.assigned_employee_id,
        title=payload.title,
        description=payload.description,
        project_id=payload.project_id,
        task_type=task_type,
        priority=payload.priority,
        depends_on=payload.depends_on,
        preferred_model_id=payload.preferred_model_id,
        require_approval=payload.require_approval,
    ))
    return result


@router.get("/workforce/tasks/{task_id}")
def get_workforce_task(task_id: str, request: Request) -> dict[str, Any]:
    engine = request.app.state.workforce_engine
    try:
        return engine.get_task(task_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/workforce/tasks")
def list_workforce_tasks(
    request: Request,
    limit: int = 100,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    engine = request.app.state.workforce_engine
    return engine.list_tasks(user_scope=scope, limit=limit)


@router.post("/workforce/tasks/{task_id}/cancel")
def cancel_workforce_task(
    task_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    engine = request.app.state.workforce_engine
    try:
        return engine.cancel_task(task_id, user_scope=scope)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/workforce/inference-log")
def list_inference_log(
    request: Request,
    limit: int = 50,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    db = request.app.state.db_manager
    with db.connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM company_inference_log
            WHERE user_scope = ?
            ORDER BY created_at DESC
            LIMIT ?;
            """,
            (scope, limit),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/workforce/inference-log", status_code=201)
def record_inference_log(
    payload: dict[str, Any],
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    db = request.app.state.db_manager
    import uuid as _uuid
    log_id = f"inf-{_uuid.uuid4().hex[:12]}"
    with db.transaction() as conn:
        conn.execute(
            """
            INSERT INTO company_inference_log (
                id, user_scope, employee_id, task_id, provider_name, model_id,
                is_free_tier, cost_usd, prompt_tokens, completion_tokens,
                latency_ms, status, error_message, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
            """,
            (
                log_id,
                scope,
                payload.get("employee_id"),
                payload.get("task_id"),
                payload.get("provider_name", ""),
                payload.get("model_id", ""),
                1 if payload.get("is_free_tier", True) else 0,
                float(payload.get("cost_usd", 0.0)),
                int(payload.get("prompt_tokens", 0)),
                int(payload.get("completion_tokens", 0)),
                float(payload.get("latency_ms", 0.0)),
                payload.get("status", "success"),
                payload.get("error_message"),
            ),
        )
    return {"id": log_id, "status": "recorded"}


@router.get("/workforce/status")
def get_workforce_status(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    scope = _resolve_user_scope(request, authorization, neuron_session)
    engine = request.app.state.workforce_engine
    reg = request.app.state.online_registry
    providers = reg.list_providers()
    models = [m.to_dict() for m in reg.list_available_models(include_paid=False)]
    antigravity_configured = any(
        "antigravity" in (p.get("name", "") + p.get("base_url", "")).lower()
        for p in providers
    )
    return {
        "providers": providers,
        "free_models_count": len(models),
        "free_only_enforced": True,
        "local_model_required": False,
        "antigravity_ai_enabled": antigravity_configured,
    }
# --------------------------------------------------------------------------- Model Discovery routes (TITAN X Model Intelligence)

class ModelDiscoverRequest(BaseModel):
    search: str = ""
    limit: int = Field(default=50, ge=1, le=200)
    include_ollama: bool = True
    timeout: float = Field(default=30.0, ge=5.0, le=120.0)


@router.get("/models/discover")
def discover_free_models_route(
    request: Request,
    search: str = "",
    limit: int = 50,
    include_ollama: bool = True,
    timeout: float = 30.0,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Discover free AI models from Hugging Face and Ollama.

    Evaluates license, size, quantization, memory, context window, capabilities,
    and hardware compatibility. Only free-tier models are returned.
    """
    scope = _resolve_user_scope(request, authorization, neuron_session)

    async def _run() -> list[dict[str, Any]]:
        models = await discover_free_models(
            hf_search=search,
            hf_limit=limit,
            include_ollama=include_ollama,
            timeout=timeout,
        )
        return [m.to_local_capability().to_dict() for m in models]

    result = asyncio_run(_run())
    return {"models": result, "count": len(result), "free_only": True}


@router.get("/inference/pool/status")
def get_inference_pool_status(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Get inference pool status (shared bounded-concurrency workers)."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    pool = getattr(request.app.state, "inference_pool", None)
    if not pool:
        return {"error": "Inference pool not initialized"}
    return pool.get_pool_status()


@router.get("/inference/pool/requests")
def list_inference_pool_requests(
    request: Request,
    limit: int = 100,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    """List inference pool requests."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    pool = getattr(request.app.state, "inference_pool", None)
    if not pool:
        return []
    return pool.list_requests(limit=limit)


@router.get("/inference/pool/requests/{request_id}")
def get_inference_pool_request(
    request_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Get a specific inference pool request."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    pool = getattr(request.app.state, "inference_pool", None)
    if not pool:
        raise HTTPException(status_code=404, detail="Inference pool not initialized")
    try:
        return pool.get_request(request_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/inference/pool/requests/{request_id}/cancel")
def cancel_inference_pool_request(
    request_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Cancel an inference pool request."""
    scope = _resolve_user_scope(request, authorization, neuron_session)
    pool = getattr(request.app.state, "inference_pool", None)
    if not pool:
        raise HTTPException(status_code=404, detail="Inference pool not initialized")
    return pool.cancel(request_id)


# --------------------------------------------------------------------------- Local Provider Health

@router.get("/inference/providers/local/health")
def get_local_provider_health(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Health check for local inference providers (llama.cpp, Ollama, MLX, ONNX)."""
    scope = _resolve_user_scope(request, authorization, neuron_session)

    async def _run() -> dict[str, Any]:
        from backend.cognitive.local_providers import (
            LlamaCppAdapter,
            OllamaAdapter,
            MLXAdapter,
            ONNXAdapter,
        )

        adapters = []
        # llama.cpp
        try:
            a = LlamaCppAdapter(model_id="llama-3.2-3b-instruct")
            adapters.append(await a.health_check())
        except Exception as exc:
            adapters.append({"adapter": "llama-cpp", "healthy": False, "error": str(exc)})
        # Ollama
        try:
            a = OllamaAdapter(model_id="llama3.2:3b")
            adapters.append(await a.health_check())
        except Exception as exc:
            adapters.append({"adapter": "ollama", "healthy": False, "error": str(exc)})
        # MLX
        try:
            a = MLXAdapter(model_id="mlx-community/Llama-3.2-3B-Instruct-4bit")
            adapters.append(await a.health_check())
        except Exception as exc:
            adapters.append({"adapter": "mlx", "healthy": False, "error": str(exc)})
        # ONNX
        try:
            a = ONNXAdapter(model_id="llama-3.2-3b", model_path="/models/llama-3.2-3b.onnx")
            adapters.append(await a.health_check())
        except Exception as exc:
            adapters.append({"adapter": "onnx", "healthy": False, "error": str(exc)})

        return {"providers": adapters, "free_only": True}

    return asyncio_run(_run())


def asyncio_run(coro) -> Any:
    """Run a coroutine from a sync FastAPI route (threadpool thread)."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    if loop.is_running():
        import concurrent.futures

        return asyncio.run_coroutine_threadsafe(coro, loop).result()
    return asyncio.run(coro)

