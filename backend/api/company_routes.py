"""FastAPI routes for NEURON Project TITAN X — 120-Employee Autonomous Virtual AI Company."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Cookie, Header, HTTPException, Request
from pydantic import BaseModel, Field

from backend.auth.service import AuthError
from backend.core.exceptions import NeuronError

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
