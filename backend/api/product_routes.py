"""Phase 14 FastAPI routes for Autonomous Product Intelligence & Evolution."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/product", tags=["product"])


class MetricsSourceRequest(BaseModel):
    name: str = Field(..., min_length=1)
    source_type: str = Field(..., min_length=1)
    config: dict[str, Any] = Field(default_factory=dict)


class MetricsSnapshotRequest(BaseModel):
    source_name: str = Field(..., min_length=1)
    time_range: str = Field(..., min_length=1)
    freshness: str = Field(..., min_length=1)
    metrics: dict[str, Any] = Field(default_factory=dict)


class RecommendationCreateRequest(BaseModel):
    title: str = Field(..., min_length=2)
    category: str = Field(..., min_length=2)
    description: str = ""
    impact: float = Field(default=5.0, ge=1.0, le=10.0)
    effort: float = Field(default=5.0, ge=1.0, le=10.0)
    risk: float = Field(default=3.0, ge=1.0, le=10.0)
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    dependencies: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    expected_outcome: str = ""


class RecommendationActionRequest(BaseModel):
    action: str = Field(..., pattern="^(accept|reject|defer|edit)$")
    title: str | None = None
    description: str | None = None
    impact: float | None = Field(default=None, ge=1.0, le=10.0)
    effort: float | None = Field(default=None, ge=1.0, le=10.0)


class ExperimentCreateRequest(BaseModel):
    name: str = Field(..., min_length=2)
    hypothesis: str = Field(..., min_length=3)
    success_metric: str = Field(..., min_length=2)
    min_sample_size: int = Field(default=100, ge=10)


class ExperimentApproveRequest(BaseModel):
    user_approved: bool = False


class ExperimentResultsRequest(BaseModel):
    baseline_conversions: int = Field(..., ge=0)
    baseline_total: int = Field(..., ge=1)
    variant_conversions: int = Field(..., ge=0)
    variant_total: int = Field(..., ge=1)


class OutcomeRecordRequest(BaseModel):
    measured_outcome: str = Field(..., min_length=2)


@router.post("/{project_id}/analyze")
def analyze_product_full(project_id: str, request: Request) -> dict[str, Any]:
    proj = request.app.state.project_manager.get_project(project_id)
    repo_map = request.app.state.repo_intelligence.analyze_repository(project_id)
    arch = request.app.state.architecture_analyzer.analyze(repo_map)

    model = request.app.state.product_understanding.analyze_product(
        project_id=project_id,
        project_name=proj["name"],
        repo_map=repo_map,
        architecture=arch,
    )
    discovery = request.app.state.feature_discovery.discover_opportunities(repo_map)
    ux = request.app.state.ux_intelligence.analyze_ux(repo_map)
    arch_evo = request.app.state.arch_evolution.analyze_evolution(repo_map)

    # Seed evidence-backed recommendations if none exist yet for this project
    rec_engine = request.app.state.product_recommendations
    if not rec_engine.list_recommendations(project_id):
        for iss in discovery["confirmed_issues"][:3]:
            rec_engine.create_recommendation(
                project_id=project_id,
                title=iss["title"],
                category=iss["type"],
                impact=8.0,
                effort=3.0,
                risk=2.0,
                confidence=0.9,
                evidence=iss["evidence"],
                expected_outcome="Resolve confirmed product/documentation gap.",
            )
        for opp in discovery["inferred_opportunities"][:2]:
            rec_engine.create_recommendation(
                project_id=project_id,
                title=opp["title"],
                category=opp["type"],
                impact=6.5,
                effort=5.0,
                risk=3.0,
                confidence=0.65,
                evidence=opp["evidence"],
                expected_outcome="Consolidate or connect product workflow.",
            )

    return {
        "product_model": model,
        "feature_discovery": discovery,
        "ux_intelligence": ux,
        "architecture_evolution": arch_evo,
    }


@router.get("/{project_id}/overview")
def get_product_overview(project_id: str, request: Request) -> dict[str, Any]:
    request.app.state.project_manager.get_project(project_id)
    return {
        "product_model": request.app.state.product_understanding.get_product_model(project_id),
        "metrics": request.app.state.product_metrics.get_latest_metrics(project_id),
        "recommendations": request.app.state.product_recommendations.list_recommendations(project_id),
        "experiments": request.app.state.product_experiments.list_experiments(project_id),
        "roadmap": request.app.state.product_evolution.get_roadmap(project_id),
        "audit_log": request.app.state.product_recommendations.list_audit_log(project_id),
    }


@router.post("/{project_id}/metrics/sources", status_code=201)
def register_metrics_source(
    project_id: str, payload: MetricsSourceRequest, request: Request
) -> dict[str, Any]:
    request.app.state.project_manager.get_project(project_id)
    return request.app.state.product_metrics.register_source(
        project_id=project_id,
        name=payload.name,
        source_type=payload.source_type,
        config=payload.config,
    )


@router.post("/{project_id}/metrics/snapshots", status_code=201)
def record_metrics_snapshot(
    project_id: str, payload: MetricsSnapshotRequest, request: Request
) -> dict[str, Any]:
    request.app.state.project_manager.get_project(project_id)
    return request.app.state.product_metrics.record_snapshot(
        project_id=project_id,
        source_name=payload.source_name,
        time_range=payload.time_range,
        freshness=payload.freshness,
        metrics=payload.metrics,
    )


@router.get("/{project_id}/metrics")
def get_product_metrics(project_id: str, request: Request) -> dict[str, Any]:
    request.app.state.project_manager.get_project(project_id)
    return request.app.state.product_metrics.get_latest_metrics(project_id)


@router.post("/{project_id}/recommendations", status_code=201)
def create_product_recommendation(
    project_id: str, payload: RecommendationCreateRequest, request: Request
) -> dict[str, Any]:
    request.app.state.project_manager.get_project(project_id)
    return request.app.state.product_recommendations.create_recommendation(
        project_id=project_id,
        title=payload.title,
        category=payload.category,
        description=payload.description,
        impact=payload.impact,
        effort=payload.effort,
        risk=payload.risk,
        confidence=payload.confidence,
        dependencies=payload.dependencies,
        evidence=payload.evidence,
        expected_outcome=payload.expected_outcome,
    )


@router.get("/{project_id}/recommendations")
def list_product_recommendations(project_id: str, request: Request) -> list[dict[str, Any]]:
    request.app.state.project_manager.get_project(project_id)
    return request.app.state.product_recommendations.list_recommendations(project_id)


@router.post("/recommendations/{rec_id}/action")
def act_on_product_recommendation(
    rec_id: str, payload: RecommendationActionRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.product_recommendations.act_on_recommendation(
        rec_id,
        action=payload.action,
        title=payload.title,
        description=payload.description,
        impact=payload.impact,
        effort=payload.effort,
    )


@router.post("/recommendations/{rec_id}/promote")
def promote_recommendation_to_task(rec_id: str, request: Request) -> dict[str, Any]:
    return request.app.state.product_evolution.promote_to_engineering_task(rec_id)


@router.post("/recommendations/{rec_id}/outcome")
def record_recommendation_outcome(
    rec_id: str, payload: OutcomeRecordRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.product_evolution.record_verified_outcome(
        rec_id, payload.measured_outcome
    )


@router.post("/{project_id}/experiments", status_code=201)
def create_product_experiment(
    project_id: str, payload: ExperimentCreateRequest, request: Request
) -> dict[str, Any]:
    request.app.state.project_manager.get_project(project_id)
    return request.app.state.product_experiments.create_experiment(
        project_id=project_id,
        name=payload.name,
        hypothesis=payload.hypothesis,
        success_metric=payload.success_metric,
        min_sample_size=payload.min_sample_size,
    )


@router.post("/experiments/{experiment_id}/approve")
def approve_product_experiment(
    experiment_id: str, payload: ExperimentApproveRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.product_experiments.approve_experiment(
        experiment_id, user_approved=payload.user_approved
    )


@router.post("/experiments/{experiment_id}/results")
def record_experiment_results(
    experiment_id: str, payload: ExperimentResultsRequest, request: Request
) -> dict[str, Any]:
    return request.app.state.product_experiments.record_results(
        experiment_id,
        baseline_conversions=payload.baseline_conversions,
        baseline_total=payload.baseline_total,
        variant_conversions=payload.variant_conversions,
        variant_total=payload.variant_total,
    )


@router.get("/{project_id}/experiments")
def list_product_experiments(project_id: str, request: Request) -> list[dict[str, Any]]:
    request.app.state.project_manager.get_project(project_id)
    return request.app.state.product_experiments.list_experiments(project_id)
