"""NEURON FastAPI application entrypoint and lifecycle management."""

from __future__ import annotations

from contextlib import asynccontextmanager
import asyncio
import logging
from pathlib import Path
from typing import AsyncGenerator

import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.api.auth_routes import router as auth_router
from backend.api.coding_routes import router as coding_router
from backend.api.company_routes import router as company_router
from backend.api.product_routes import router as product_router
from backend.api.routes import router as v1_router
from backend.api.updater_routes import router as updater_router
from backend.auth.service import AdminService, AuthService
from backend.company.comms import CompanyCommsService
from backend.company.learning import SelfLearningService
from backend.company.orchestrator import CompanyOrchestrator
from backend.company.employee_model_service import EmployeeModelService
from backend.company.registry import CompanyRegistryService
from backend.company.workforce_engine import ConcurrentWorkforceEngine
from backend.company.training import AgentTrainingService
from backend.updater.service import UpdaterService
from backend.coding.architecture_analyzer import ArchitectureAnalyzer
from backend.coding.build_manager import BuildManager
from backend.coding.coding_engine import AutonomousCodingEngine
from backend.coding.debugging_engine import AutonomousDebuggingEngine
from backend.coding.documentation_engine import DocumentationEngine
from backend.coding.execution_engine import ExecutionEngine
from backend.coding.git_engine import GitManagementEngine
from backend.coding.impact_analyzer import Phase11ImpactAnalyzer
from backend.coding.patch_engine import FilePatchEngine
from backend.coding.performance_analyzer import PerformanceAnalyzer
from backend.coding.project_intelligence import PersistentProjectIntelligence
from backend.coding.project_orchestrator import ProjectOrchestrator
from backend.coding.regression_engine import RegressionEngine
from backend.coding.release_manager import ReleaseManager
from backend.coding.repo_intelligence import RepositoryIntelligenceEngine
from backend.coding.security_intelligence import SecurityIntelligenceEngine
from backend.coding.test_generator import TestGenerationEngine
from backend.product.arch_evolution import ArchitectureEvolutionEngine
from backend.product.discovery import FeatureDiscoveryEngine
from backend.product.evolution import ProductEvolutionEngine
from backend.product.experiments import ExperimentationEngine
from backend.product.metrics import ProductMetricsEngine
from backend.product.recommendations import IntelligentRecommendationEngine
from backend.product.understanding import ProductUnderstandingEngine
from backend.product.ux_intelligence import UXIntelligenceEngine
from backend.coding.verification_engine import VerificationEngine
from backend.cognitive.inference_pool import InferencePool
from backend.cognitive.local_providers import build_local_adapter
from backend.cognitive.model_discovery import discover_free_models
from backend.cognitive.online_registry import OnlineModelRegistry
from backend.cognitive.router import ModelRouter
from backend.autonomous.health import ProjectHealthEngine
from backend.autonomous.impact import ChangeImpactEngine
from backend.autonomous.insights import ProactiveInsightEngine
from backend.autonomous.monitor import ProjectMonitorEngine
from backend.autonomous.scheduler import IntelligentScheduler
from backend.autonomous.planning_engine import PlanningEngine, SkillRegistry
from backend.autonomous.living_world_bridge import init_living_world_bridge, get_living_world_bridge
from backend.autonomous.audit_logger import init_audit_logger, get_audit_logger
from backend.autonomous.team_orchestrator import TeamOrchestrator
from backend.autonomous.project_builder import UnifiedProjectBuilder
from backend.tools.registry import tool_registry
from backend.tools.engineering import register_core_tools
from backend.tools.security import register_security_tools
from backend.tools.game_dev import register_game_dev_tools
from backend.tools.cloud_devops import register_cloud_devops_tools
from backend.tools.ai_data import register_ai_data_tools
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.cognitive.engine import CognitiveIntelligenceEngine
from backend.collective.engine import CollectiveIntelligenceEngine
from backend.lab.command_center import MacCommandCenter
from backend.lab.computer_control import ComputerControlService
from backend.lab.digital_twin import MacDigitalTwinService
from backend.lab.voice import VoiceService
from backend.lab.workstations import WorkstationService
from backend.core.config import Settings, get_settings
from backend.core.events import EventBus
from backend.core.exceptions import register_exception_handlers
from backend.core.logging import configure_logging, get_logger
from backend.core.resource_monitor import ResourceMonitor
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.memory.consolidation import MemoryConsolidationEngine
from backend.memory.service import MemoryEngine
from backend.reports.generator import TechnicalReportGenerator
from backend.search.retrieval import HybridRetrievalEngine
from backend.core.csrf import CSRFMiddleware
from backend.core.rate_limit import RateLimitMiddleware
from backend.security.autonomous import AutonomousPermissionManager
from backend.security.boundaries import SecurityHeadersMiddleware
from backend.world.simulation import WorldSimulationEngine
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory for NEURON backend."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)
    logger = get_logger("neuron.app")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        logger.info(
            "Starting NEURON backend",
            extra={
                "extra_data": {
                    "version": resolved_settings.app_version,
                    "environment": resolved_settings.environment,
                    "db_path": str(resolved_settings.db_path),
                }
            },
        )
        startup_start = asyncio.get_event_loop().time()
        
        db_manager = DatabaseManager(resolved_settings.db_path)
        migration_runner = MigrationRunner(db_manager, resolved_settings.migrations_dir)
        applied = migration_runner.apply_pending()
        resource_monitor = ResourceMonitor(resolved_settings.data_dir)

        app.state.settings = resolved_settings
        app.state.db_manager = db_manager
        app.state.migration_runner = migration_runner
        app.state.resource_monitor = resource_monitor
        project_manager = ProjectManager(db_manager)
        indexing_pipeline = IndexingPipeline(db_manager)
        app.state.project_manager = project_manager
        app.state.indexing_pipeline = indexing_pipeline
        memory_engine = MemoryEngine(db_manager)
        graph_engine = KnowledgeGraphEngine(db_manager)
        app.state.memory_engine = memory_engine
        app.state.graph_engine = graph_engine
        app.state.consolidation_engine = MemoryConsolidationEngine(db_manager, memory_engine)
        retrieval_engine = HybridRetrievalEngine(db_manager, memory_engine, graph_engine)
        app.state.retrieval_engine = retrieval_engine
        app.state.cognitive_engine = CognitiveIntelligenceEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            graph_engine=graph_engine,
            retrieval_engine=retrieval_engine,
            offline_mode=resolved_settings.offline_mode,
        )
        app.state.report_generator = TechnicalReportGenerator(db_manager, project_manager)
        event_bus = EventBus(max_events=250)
        event_bus.bind_loop(asyncio.get_running_loop())
        app.state.event_bus = event_bus

        permission_manager = AutonomousPermissionManager(db_manager)
        impact_engine = ChangeImpactEngine(db_manager)
        insight_engine = ProactiveInsightEngine(db_manager)
        health_engine = ProjectHealthEngine(db_manager)
        monitor_engine = ProjectMonitorEngine(
            db_manager=db_manager,
            indexing_pipeline=indexing_pipeline,
            impact_engine=impact_engine,
            permission_manager=permission_manager,
            event_bus=event_bus,
        )
        scheduler = IntelligentScheduler(
            db_manager=db_manager,
            monitor_engine=monitor_engine,
            consolidation_engine=app.state.consolidation_engine,
            graph_engine=graph_engine,
            insight_engine=insight_engine,
            health_engine=health_engine,
            permission_manager=permission_manager,
            event_bus=event_bus,
        )
        # Run scheduler recovery synchronously (it's fast and non-blocking)
        try:
            recovered = scheduler.recover_stale_jobs()
            if recovered:
                logger.info("Scheduler recovered stale jobs", count=recovered)
        except Exception as e:
            logger.warning("Scheduler recovery failed", error=str(e))

        app.state.permission_manager = permission_manager
        app.state.impact_engine = impact_engine
        app.state.insight_engine = insight_engine
        app.state.health_engine = health_engine
        app.state.monitor_engine = monitor_engine
        app.state.scheduler = scheduler
        app.state.world_engine = WorldSimulationEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            retrieval_engine=retrieval_engine,
            cognitive_engine=app.state.cognitive_engine,
            report_generator=app.state.report_generator,
            permission_manager=permission_manager,
            event_bus=event_bus,
        )
        app.state.collective_engine = CollectiveIntelligenceEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            graph_engine=graph_engine,
            retrieval_engine=retrieval_engine,
            cognitive_engine=app.state.cognitive_engine,
            report_generator=app.state.report_generator,
            permission_manager=permission_manager,
            event_bus=event_bus,
        )
        digital_twin = MacDigitalTwinService(
            db_manager=db_manager,
            permission_manager=permission_manager,
            event_bus=event_bus,
        )
        app.state.digital_twin = digital_twin
        app.state.workstations = WorkstationService(db_manager=db_manager)
        app.state.voice_service = VoiceService(db_manager=db_manager, event_bus=event_bus)
        from backend.organization import OrganizationService

        app.state.organization = OrganizationService(
            db_manager=db_manager,
            voice_service=app.state.voice_service,
            event_bus=event_bus,
        )
        app.state.command_center = MacCommandCenter(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            digital_twin=digital_twin,
            world_engine=app.state.world_engine,
            permission_manager=permission_manager,
            event_bus=event_bus,
        )
        app.state.computer_control = ComputerControlService(
            db_manager=db_manager,
            permission_manager=permission_manager,
            event_bus=event_bus,
        )

        # Phase 10: Cloud-Powered Autonomous Coding Engine
        online_registry = OnlineModelRegistry(db_manager=db_manager)
        model_router = ModelRouter(online_registry)
        repo_intelligence = RepositoryIntelligenceEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            graph_engine=graph_engine,
        )
        patch_engine = FilePatchEngine(db_manager=db_manager)
        git_engine = GitManagementEngine()
        execution_engine = ExecutionEngine(
            db_manager=db_manager,
            permission_manager=permission_manager,
        )
        verification_engine = VerificationEngine(execution_engine=execution_engine)
        debugging_engine = AutonomousDebuggingEngine(
            model_router=model_router,
            patch_engine=patch_engine,
            verification_engine=verification_engine,
        )
        project_intel = PersistentProjectIntelligence(db_manager, memory_engine)
        coding_engine = AutonomousCodingEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            repo_intelligence=repo_intelligence,
            model_router=model_router,
            patch_engine=patch_engine,
            git_engine=git_engine,
            execution_engine=execution_engine,
            verification_engine=verification_engine,
            debugging_engine=debugging_engine,
            permission_manager=permission_manager,
            event_bus=event_bus,
            project_intelligence=project_intel,
        )
        app.state.online_registry = online_registry
        app.state.model_router = model_router
        app.state.repo_intelligence = repo_intelligence
        app.state.patch_engine = patch_engine
        app.state.git_engine = git_engine
        app.state.execution_engine = execution_engine
        app.state.verification_engine = verification_engine
        app.state.debugging_engine = debugging_engine
        app.state.coding_engine = coding_engine
        app.state.architecture_analyzer = ArchitectureAnalyzer()
        app.state.phase11_impact = Phase11ImpactAnalyzer(impact_engine)
        app.state.project_intelligence = project_intel

        # Phase 13: Autonomous Project Engineering
        project_orchestrator = ProjectOrchestrator(db_manager)
        # Resume interrupted milestones synchronously (it's fast and non-blocking)
        try:
            resumed = project_orchestrator.resume_interrupted_milestones()
            if resumed:
                logger.info("Project orchestrator resumed interrupted milestones", count=resumed)
        except Exception as e:
            logger.warning("Project orchestrator resume failed", error=str(e))
        app.state.project_orchestrator = project_orchestrator
        app.state.build_manager = BuildManager(db_manager, execution_engine)
        app.state.test_generator = TestGenerationEngine(execution_engine)
        app.state.regression_engine = RegressionEngine(db_manager, execution_engine)
        app.state.performance_analyzer = PerformanceAnalyzer(execution_engine)
        app.state.security_intelligence = SecurityIntelligenceEngine()
        app.state.documentation_engine = DocumentationEngine()
        app.state.release_manager = ReleaseManager(db_manager)

        # Phase 14: Autonomous Product Intelligence & Evolution Engine
        prod_understanding = ProductUnderstandingEngine(db_manager, graph_engine)
        prod_recs = IntelligentRecommendationEngine(db_manager)
        app.state.product_understanding = prod_understanding
        app.state.feature_discovery = FeatureDiscoveryEngine()
        app.state.ux_intelligence = UXIntelligenceEngine()
        app.state.arch_evolution = ArchitectureEvolutionEngine()
        app.state.product_metrics = ProductMetricsEngine(db_manager)
        app.state.product_recommendations = prod_recs
        app.state.product_experiments = ExperimentationEngine(db_manager)
        app.state.product_evolution = ProductEvolutionEngine(
            db_manager=db_manager,
            recommendations=prod_recs,
            orchestrator=project_orchestrator,
            memory_engine=memory_engine,
        )

        # Public Launch: Authentication, Super Admin & Per-User Isolation
        auth_service = AuthService(db_manager, resolved_settings.data_dir)
        auth_service.ensure_owner_setup_token()
        app.state.auth_service = auth_service
        app.state.admin_service = AdminService(db_manager)
        app.state.user_profiles = {}
        app.state.updater_service = UpdaterService(
            current_version=resolved_settings.app_version,
            public_key_b64=None,
            channel="stable",
        )

        # NEURON Project TITAN X: 120-Employee Autonomous Virtual AI Company
        company_registry = CompanyRegistryService(db_manager=db_manager)
        company_comms = CompanyCommsService(
            db_manager=db_manager,
            registry=company_registry,
            event_bus=event_bus,
        )
        company_learning = SelfLearningService(db_manager=db_manager)
        company_orchestrator = CompanyOrchestrator(
            db_manager=db_manager,
            registry=company_registry,
            comms=company_comms,
            cognitive_engine=app.state.cognitive_engine,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            permission_manager=permission_manager,
            event_bus=event_bus,
            max_concurrent_workers=2,
            model_router=model_router,
            learning_service=company_learning,
        )
        company_training = AgentTrainingService(
            db_manager=db_manager,
            registry=company_registry,
            learning=company_learning,
            autonomous_worker=company_orchestrator.autonomous_worker,
            data_dir=resolved_settings.data_dir,
        )

        # Phase 5: Autonomous Technology Company Engine
        # Execution Environment
        sandbox_manager = SandboxManager(Path(resolved_settings.data_dir) / "workspaces")
        default_limits = ResourceLimits(
            max_cpu_time_seconds=60,
            max_memory_bytes=512 * 1024 * 1024,
            max_processes=32,
        )

        # Tool Registry
        default_sandbox = sandbox_manager.get_sandbox("default", default_limits)
        register_core_tools(
            sandbox_executor=default_sandbox,
            project_root=str(resolved_settings.data_dir / "projects"),
            indexing_pipeline=indexing_pipeline,
        )
        register_security_tools(
            sandbox_executor=default_sandbox,
            project_root=str(resolved_settings.data_dir / "projects"),
            permission_manager=permission_manager,
        )
        register_game_dev_tools(
            sandbox_executor=default_sandbox,
            project_root=str(resolved_settings.data_dir / "projects"),
        )
        register_cloud_devops_tools(
            sandbox_executor=default_sandbox,
            project_root=str(resolved_settings.data_dir / "projects"),
        )
        register_ai_data_tools(
            sandbox_executor=default_sandbox,
            project_root=str(resolved_settings.data_dir / "projects"),
            model_router=model_router,
        )

        # Planning Engine
        planning_engine = PlanningEngine(
            cognitive_engine=app.state.cognitive_engine,
            tool_registry=tool_registry,
            model_router=model_router,
        )

        # Skill Registry
        skill_registry = SkillRegistry(db_manager)

        # Team Orchestrator
        team_orchestrator = TeamOrchestrator(
            db_manager=db_manager,
            registry=company_registry,
            comms=company_comms,
            event_bus=event_bus,
        )

        # Unified Project Builder
        project_builder = UnifiedProjectBuilder(
            db_manager=db_manager,
            orchestrator=company_orchestrator,
            registry=company_registry,
            team_orchestrator=team_orchestrator,
            planning_engine=planning_engine,
        )

        app.state.company_registry = company_registry
        app.state.company_comms = company_comms
        app.state.company_orchestrator = company_orchestrator
        app.state.company_learning = company_learning
        app.state.company_training = company_training
        app.state.sandbox_manager = sandbox_manager
        app.state.tool_registry = tool_registry
        app.state.planning_engine = planning_engine
        app.state.skill_registry = skill_registry
        app.state.team_orchestrator = team_orchestrator
        app.state.project_builder = project_builder

        # Living World Visual Bridge
        living_world_bridge = init_living_world_bridge()
        app.state.living_world_bridge = living_world_bridge

        # NEURON TITAN X Workforce Engine — concurrent scheduler for 120 employees
        employee_model_service = EmployeeModelService(
            db_manager=db_manager,
            registry=company_registry,
            online_registry=online_registry,
        )
        workforce_engine = ConcurrentWorkforceEngine(
            db_manager=db_manager,
            registry=company_registry,
            employee_model_service=employee_model_service,
            online_registry=online_registry,
            model_router=model_router,
            max_concurrent_workers=12,
            max_concurrent_model_requests=4,
        )
        workforce_engine.set_living_world_bridge(living_world_bridge)
        app.state.employee_model_service = employee_model_service
        app.state.workforce_engine = workforce_engine
        # Start workforce engine in background with timeout
        asyncio.create_task(_start_workforce_with_timeout(workforce_engine, logger))

        # NEURON TITAN X Inference Pool — shared bounded-concurrency inference workers
        inference_pool = InferencePool(
            model_router=model_router,
            max_concurrent_requests=4,
            enable_local_fallback=True,
        )
        # Start inference pool in background with timeout
        asyncio.create_task(_start_inference_pool_with_timeout(inference_pool, logger))
        app.state.inference_pool = inference_pool

        # Audit Logger
        audit_logger = init_audit_logger()
        app.state.audit_logger = audit_logger

        startup_duration = asyncio.get_event_loop().time() - startup_start
        logger.info(
            "NEURON backend initialized",
            extra={"extra_data": {"applied_migrations": applied, "startup_duration_ms": round(startup_duration * 1000, 1)}},
        )
        try:
            yield
        finally:
            logger.info("Shutting down NEURON backend cleanly")
            # Graceful shutdown
            await _graceful_shutdown(app.state, logger)

    app = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        docs_url="/api/docs" if resolved_settings.environment != "production" else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware, settings=resolved_settings)
    app.add_middleware(CSRFMiddleware)
    # WSAuthMiddleware removed - WebSocket authentication handled by route handler
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization", "X-CSRF-Token"],
    )

    # Request ID middleware — adds X-Request-ID to every request for structured logging
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    register_exception_handlers(app)
    app.include_router(v1_router)
    app.include_router(coding_router)
    app.include_router(product_router)
    app.include_router(auth_router)
    app.include_router(updater_router)
    app.include_router(company_router)

    return app


async def _start_workforce_with_timeout(workforce_engine: ConcurrentWorkforceEngine, logger: logging.Logger) -> None:
    """Start workforce engine with timeout to prevent blocking startup."""
    try:
        await asyncio.wait_for(workforce_engine.start(), timeout=10.0)
        logger.info("Workforce engine started successfully")
    except asyncio.TimeoutError:
        logger.warning("Workforce engine startup timed out after 10s - continuing without it")
    except Exception as exc:
        logger.error(f"Workforce engine startup failed: {exc}")


async def _start_inference_pool_with_timeout(inference_pool: InferencePool, logger: logging.Logger) -> None:
    """Start inference pool with timeout to prevent blocking startup."""
    try:
        await asyncio.wait_for(inference_pool.start(num_workers=4), timeout=15.0)
        logger.info("Inference pool started successfully")
    except asyncio.TimeoutError:
        logger.warning("Inference pool startup timed out after 15s - continuing without it")
    except Exception as exc:
        logger.error(f"Inference pool startup failed: {exc}")


async def _graceful_shutdown(state: object, logger: logging.Logger) -> None:
    """Gracefully shutdown background services."""
    try:
        workforce_engine = getattr(state, "workforce_engine", None)
        if workforce_engine:
            await asyncio.wait_for(workforce_engine.stop(), timeout=5.0)
    except Exception as exc:
        logger.warning(f"Workforce engine shutdown error: {exc}")

    try:
        inference_pool = getattr(state, "inference_pool", None)
        if inference_pool:
            await asyncio.wait_for(inference_pool.stop(), timeout=5.0)
    except Exception as exc:
        logger.warning(f"Inference pool shutdown error: {exc}")

    try:
        scheduler = getattr(state, "scheduler", None)
        if scheduler:
            await asyncio.wait_for(scheduler.stop(), timeout=5.0)
    except Exception as exc:
        logger.warning(f"Scheduler shutdown error: {exc}")


app = create_app()
