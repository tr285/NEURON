"""Phase 10 FastAPI routes for Autonomous Coding & Online Model Registry."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1", tags=["coding"])


class CodingTaskCreateRequest(BaseModel):
    project_id: str
    prompt: str = Field(..., min_length=3, max_length=12000)
    mode: str = Field(default="controlled", pattern="^(controlled|autonomous)$")
    preferred_provider: str | None = None
    preferred_model: str | None = None
    test_command: str | None = None
    auto_approve: bool = False


class CodingTaskApproveRequest(BaseModel):
    user_approved: bool = True


class ProviderKeyRequest(BaseModel):
    api_key: str = Field(..., min_length=4)
    account_id: str | None = None


class ProviderToggleRequest(BaseModel):
    enabled: bool


class ProviderTestRequest(BaseModel):
    provider_name: str


class ProjectIndexRequest(BaseModel):
    project_id: str


class ImpactAnalysisRequest(BaseModel):
    target_files: list[str] = Field(..., min_length=1)


class ArchitectureGenerateRequest(BaseModel):
    write_to_repo: bool = False


@router.post("/coding/tasks", status_code=201)
async def create_coding_task(payload: CodingTaskCreateRequest, request: Request) -> dict[str, Any]:
    engine = request.app.state.coding_engine
    return await engine.start_task(
        project_id=payload.project_id,
        prompt=payload.prompt,
        mode=payload.mode,
        preferred_provider=payload.preferred_provider,
        preferred_model=payload.preferred_model,
        test_command=payload.test_command,
        auto_approve=payload.auto_approve,
    )


@router.get("/coding/tasks")
def list_coding_tasks(
    request: Request, project_id: str | None = None, limit: int = 30
) -> list[dict[str, Any]]:
    return request.app.state.coding_engine.list_tasks(project_id=project_id, limit=limit)


@router.get("/coding/tasks/{task_id}")
def get_coding_task(task_id: str, request: Request) -> dict[str, Any]:
    return request.app.state.coding_engine.get_task(task_id)


@router.post("/coding/tasks/{task_id}/approve")
async def approve_coding_task(
    task_id: str, payload: CodingTaskApproveRequest, request: Request
) -> dict[str, Any]:
    return await request.app.state.coding_engine.approve_and_execute(
        task_id, user_approved=payload.user_approved
    )


@router.post("/coding/tasks/{task_id}/cancel")
def cancel_coding_task(task_id: str, request: Request) -> dict[str, Any]:
    return request.app.state.coding_engine.cancel_task(task_id)


@router.get("/coding/tasks/{task_id}/diff")
def get_coding_task_diff(task_id: str, request: Request) -> dict[str, Any]:
    task = request.app.state.coding_engine.get_task(task_id)
    patches = request.app.state.patch_engine.list_task_patches(task_id)
    previews = (task.get("plan") or {}).get("previews", [])
    return {"task_id": task_id, "applied_patches": patches, "planned_previews": previews}


@router.get("/coding/tasks/{task_id}/logs")
def get_coding_task_logs(task_id: str, request: Request) -> list[dict[str, Any]]:
    return request.app.state.coding_engine.get_task_logs(task_id)


@router.post("/coding/tasks/{task_id}/rollback")
def rollback_coding_task(task_id: str, request: Request) -> dict[str, Any]:
    return request.app.state.coding_engine.rollback_task(task_id)


@router.get("/coding/commands/history")
def list_command_history(
    request: Request, task_id: str | None = None, limit: int = 50
) -> list[dict[str, Any]]:
    return request.app.state.execution_engine.list_history(task_id=task_id, limit=limit)


@router.get("/models/providers")
def list_online_providers(request: Request) -> list[dict[str, Any]]:
    return request.app.state.online_registry.list_providers()


@router.post("/models/providers/{provider_name}/key")
def set_provider_key(
    provider_name: str, payload: ProviderKeyRequest, request: Request
) -> dict[str, Any]:
    reg = request.app.state.online_registry
    try:
        reg.set_api_key(provider_name, payload.api_key)
        if payload.account_id and provider_name == "cloudflare":
            prov = reg.get_provider(provider_name)
            cfg = dict(prov.get("config") or {})
            cfg["account_id"] = payload.account_id
            reg.register_provider(
                name=prov["name"],
                provider_type=prov["provider_type"],
                base_url=prov["base_url"],
                enabled=prov["enabled"],
                allow_paid=prov["allow_paid"],
                config=cfg,
            )
        return reg.get_provider(provider_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/models/providers/{provider_name}/toggle")
def toggle_provider(
    provider_name: str, payload: ProviderToggleRequest, request: Request
) -> dict[str, Any]:
    try:
        return request.app.state.online_registry.set_provider_enabled(
            provider_name, payload.enabled
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/models/available")
def list_available_models(
    request: Request, include_paid: bool = False
) -> list[dict[str, Any]]:
    models = request.app.state.online_registry.list_available_models(
        include_paid=include_paid
    )
    return [m.to_dict() for m in models]


@router.post("/models/providers/test")
async def test_online_provider(
    payload: ProviderTestRequest, request: Request
) -> dict[str, Any]:
    try:
        return await request.app.state.online_registry.check_provider_health(
            payload.provider_name
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --- Phase 10 Agent Task & AI Usage Endpoints ---


@router.post("/agent/tasks", status_code=201)
async def create_agent_task(payload: CodingTaskCreateRequest, request: Request) -> dict[str, Any]:
    return await create_coding_task(payload, request)


@router.get("/agent/tasks/{task_id}")
def get_agent_task(task_id: str, request: Request) -> dict[str, Any]:
    return get_coding_task(task_id, request)


@router.post("/agent/tasks/{task_id}/approve")
async def approve_agent_task(
    task_id: str, payload: CodingTaskApproveRequest, request: Request
) -> dict[str, Any]:
    return await approve_coding_task(task_id, payload, request)


@router.post("/agent/tasks/{task_id}/cancel")
def cancel_agent_task(task_id: str, request: Request) -> dict[str, Any]:
    return cancel_coding_task(task_id, request)


@router.get("/ai/providers/status")
def get_ai_providers_status(request: Request) -> dict[str, Any]:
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


@router.get("/ai/usage")
def get_ai_usage(request: Request) -> dict[str, Any]:
    reg = request.app.state.online_registry
    coding_engine = request.app.state.coding_engine
    providers = reg.list_providers()
    tasks = coding_engine.list_tasks(limit=100)
    prompt_tokens = 0
    completion_tokens = 0
    total_cost = 0.0
    by_provider: dict[str, int] = {}
    for t in tasks:
        prov = t.get("selected_provider")
        if prov:
            by_provider[prov] = by_provider.get(prov, 0) + 1
        plan = t.get("plan") or {}
        usage = plan.get("usage") or {}
        prompt_tokens += int(usage.get("prompt_tokens") or usage.get("promptTokenCount") or 0)
        completion_tokens += int(usage.get("completion_tokens") or usage.get("candidatesTokenCount") or 0)
        total_cost += float(plan.get("cost_usd") or 0.0)
    return {
        "providers": providers,
        "tasks_executed": len(tasks),
        "tasks_by_provider": by_provider,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
        "estimated_cost_usd": round(total_cost, 6),
        "antigravity_ai_invoked": False,
        "antigravity_credits_used": 0,
        "antigravity_endpoints_configured": 0,
    }


@router.get("/coding/projects")
def list_coding_projects(request: Request) -> list[dict[str, Any]]:
    return request.app.state.project_manager.list_projects()


@router.post("/coding/projects/index")
def index_coding_project(payload: ProjectIndexRequest, request: Request) -> dict[str, Any]:
    job = request.app.state.indexing_pipeline.run_index_sync(payload.project_id)
    repo_map = request.app.state.repo_intelligence.analyze_repository(payload.project_id)
    graph_sync = request.app.state.repo_intelligence.build_dependency_graph(
        payload.project_id, repo_map=repo_map
    )
    arch = request.app.state.architecture_analyzer.analyze(repo_map)
    request.app.state.project_intelligence.record_architecture(
        payload.project_id, repo_map, arch
    )
    return {
        "indexing_job": job,
        "repository_map": repo_map.to_dict(),
        "dependency_graph": graph_sync,
        "architecture": arch.to_dict(),
    }


@router.get("/coding/projects/{project_id}/map")
def get_project_repo_map(project_id: str, request: Request) -> dict[str, Any]:
    return request.app.state.repo_intelligence.analyze_repository(project_id).to_dict()


@router.get("/coding/projects/{project_id}/search")
def semantic_search_project(
    project_id: str,
    q: str,
    request: Request,
    search_type: str = "all",
    limit: int = 15,
) -> dict[str, Any]:
    return request.app.state.repo_intelligence.semantic_search(
        project_id=project_id, query=q, search_type=search_type, limit=limit
    )


@router.get("/coding/projects/{project_id}/architecture")
def get_project_architecture(project_id: str, request: Request) -> dict[str, Any]:
    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    return request.app.state.architecture_analyzer.analyze(repo_map).to_dict()


@router.post("/coding/projects/{project_id}/architecture/generate")
def generate_project_architecture(
    project_id: str, payload: ArchitectureGenerateRequest, request: Request
) -> dict[str, Any]:
    from pathlib import Path

    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    arch = request.app.state.architecture_analyzer.analyze(repo_map)
    mem = request.app.state.project_intelligence.record_architecture(project_id, repo_map, arch)
    written_path = None
    if payload.write_to_repo:
        out_path = Path(repo_map.root_path) / "PROJECT_ARCHITECTURE.md"
        out_path.write_text(arch.markdown, encoding="utf-8")
        written_path = str(out_path)
    return {"architecture": arch.to_dict(), "memory_id": mem["id"], "written_path": written_path}


@router.post("/coding/projects/{project_id}/impact")
def analyze_project_impact(
    project_id: str, payload: ImpactAnalysisRequest, request: Request
) -> dict[str, Any]:
    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    return request.app.state.phase11_impact.analyze_files(
        project_id=project_id,
        target_files=payload.target_files,
        repo_map=repo_map,
    )


@router.get("/coding/projects/{project_id}/graph")
def get_project_dependency_graph(project_id: str, request: Request) -> dict[str, Any]:
    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    sync_info = request.app.state.repo_intelligence.build_dependency_graph(
        project_id, repo_map=repo_map
    )
    ge = request.app.state.graph_engine
    graph_data = {
        "nodes": ge.list_nodes(project_id=project_id, limit=200),
        "edges": ge.list_edges(project_id=project_id, limit=200),
    }
    return {"sync": sync_info, "graph": graph_data}


@router.get("/coding/projects/{project_id}/memory")
def get_project_persistent_memory(project_id: str, request: Request) -> dict[str, Any]:
    return request.app.state.project_intelligence.get_project_intelligence(project_id)


class FeaturePlanRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=12000)


@router.post("/coding/projects/{project_id}/plan")
def create_feature_plan(
    project_id: str, payload: FeaturePlanRequest, request: Request
) -> dict[str, Any]:
    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    arch = request.app.state.architecture_analyzer.analyze(repo_map)
    ctx = request.app.state.repo_intelligence.build_dynamic_context(
        project_id=project_id, query=payload.prompt, token_budget=4000
    )
    plan = request.app.state.coding_engine.feature_planner.create_plan(
        prompt=payload.prompt,
        repo_map=repo_map,
        architecture=arch,
        relevant_files=[f["relative_path"] for f in ctx["files"]],
    )
    return plan.to_dict()


@router.get("/coding/projects/{project_id}/migrations/analyze")
def analyze_project_migrations(project_id: str, request: Request) -> dict[str, Any]:
    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    return request.app.state.coding_engine.migration_intel.analyze_sql_changes(
        repo_map=repo_map
    ).to_dict()


@router.get("/coding/tasks/{task_id}/review")
def get_coding_task_review(task_id: str, request: Request) -> dict[str, Any]:
    task = request.app.state.coding_engine.get_task(task_id)
    ver = task.get("verification") or {}
    return {
        "task_id": task_id,
        "code_review": ver.get("code_review"),
        "debug_history": ver.get("debug_history", []),
        "impact_analysis": (task.get("plan") or {}).get("impact_analysis"),
        "migration_analysis": (task.get("plan") or {}).get("migration_analysis"),
        "feature_plan": (task.get("plan") or {}).get("feature_plan"),
    }


# Phase 13: Autonomous Project Engineering Endpoints
class MilestoneCreateRequest(BaseModel):
    title: str = Field(..., min_length=2)
    description: str = ""
    depends_on: list[str] = Field(default_factory=list)
    assigned_agent: str = "agent-orion"


class MilestoneUpdateRequest(BaseModel):
    status: str
    blocked_reason: str | None = None


class BuildRunRequest(BaseModel):
    command: str | None = None
    user_approved: bool = False


class RegressionRunRequest(BaseModel):
    command: str = "python3 -m pytest -q"
    user_approved: bool = False


class ReleasePrepareRequest(BaseModel):
    version: str = Field(..., min_length=1)
    build_passed: bool = False
    tests_passed: bool = False
    security_passed: bool = False
    docs_present: bool = False


class ReleaseApproveRequest(BaseModel):
    user_approved: bool = False


@router.get("/engineering/{project_id}/progress")
def get_engineering_progress(project_id: str, request: Request) -> dict[str, Any]:
    return request.app.state.project_orchestrator.get_progress(project_id)


@router.post("/engineering/{project_id}/milestones", status_code=201)
def create_engineering_milestone(
    project_id: str, payload: MilestoneCreateRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.project_orchestrator.create_milestone(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        depends_on=payload.depends_on,
        assigned_agent=payload.assigned_agent,
    )


@router.put("/engineering/milestones/{milestone_id}")
def update_engineering_milestone(
    milestone_id: str, payload: MilestoneUpdateRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.project_orchestrator.update_milestone(
        milestone_id, status=payload.status, blocked_reason=payload.blocked_reason
    )


@router.post("/engineering/{project_id}/build")
def run_engineering_build(
    project_id: str, payload: BuildRunRequest, request: Request
) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    return request.app.state.build_manager.run_build(
        project_id=project_id,
        workspace_root=Path(proj["root_path"]).resolve(),
        command=payload.command,
        user_approved=payload.user_approved,
    )


@router.get("/engineering/{project_id}/builds")
def list_engineering_builds(project_id: str, request: Request) -> list[dict[str, Any]]:
    return request.app.state.build_manager.list_builds(project_id)


@router.get("/engineering/{project_id}/tests/coverage")
def get_engineering_test_coverage(project_id: str, request: Request) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    return request.app.state.test_generator.analyze_coverage_gaps(Path(proj["root_path"]).resolve())


@router.post("/engineering/{project_id}/tests/generate")
def generate_engineering_tests(
    project_id: str, request: Request, write_file: bool = False
) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    return request.app.state.test_generator.generate_unit_test_scaffold(
        Path(proj["root_path"]).resolve(), write_file=write_file
    )


@router.post("/engineering/{project_id}/regression/baseline")
def record_engineering_baseline(
    project_id: str, payload: RegressionRunRequest, request: Request
) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    return request.app.state.regression_engine.record_baseline(
        project_id=project_id,
        workspace_root=Path(proj["root_path"]).resolve(),
        command=payload.command,
        user_approved=payload.user_approved,
    )


@router.post("/engineering/{project_id}/regression/check")
def check_engineering_regressions(
    project_id: str, payload: RegressionRunRequest, request: Request
) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    return request.app.state.regression_engine.check_regressions(
        project_id=project_id,
        workspace_root=Path(proj["root_path"]).resolve(),
        command=payload.command,
        user_approved=payload.user_approved,
    )


@router.get("/engineering/{project_id}/performance")
def analyze_engineering_performance(project_id: str, request: Request) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    return request.app.state.performance_analyzer.analyze_project(
        project_id=project_id, workspace_root=Path(proj["root_path"]).resolve()
    )


@router.get("/engineering/{project_id}/security")
def scan_engineering_security(project_id: str, request: Request) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    return request.app.state.security_intelligence.scan_project(
        project_id=project_id, workspace_root=Path(proj["root_path"]).resolve()
    )


@router.post("/engineering/{project_id}/docs/generate")
def generate_engineering_docs(
    project_id: str, request: Request, overwrite_existing: bool = False
) -> dict[str, Any]:
    from pathlib import Path

    proj = request.app.state.project_manager.get_project(project_id)
    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    arch = request.app.state.architecture_analyzer.analyze(repo_map)
    return request.app.state.documentation_engine.generate_docs(
        workspace_root=Path(proj["root_path"]).resolve(),
        project_name=proj["name"],
        repo_map=repo_map,
        architecture=arch,
        overwrite_existing=overwrite_existing,
    )


@router.post("/engineering/{project_id}/release/prepare", status_code=201)
def prepare_engineering_release(
    project_id: str, payload: ReleasePrepareRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.release_manager.prepare_release_candidate(
        project_id=project_id,
        version=payload.version,
        build_passed=payload.build_passed,
        tests_passed=payload.tests_passed,
        security_passed=payload.security_passed,
        docs_present=payload.docs_present,
    )


@router.post("/engineering/release/{release_id}/approve")
def approve_engineering_release(
    release_id: str, payload: ReleaseApproveRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.release_manager.approve_release(
        release_id, user_approved=payload.user_approved
    )


@router.get("/engineering/{project_id}/releases")
def list_engineering_releases(project_id: str, request: Request) -> list[dict[str, Any]]:
    return request.app.state.release_manager.list_releases(project_id)
