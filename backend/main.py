"""NEURON FastAPI application entrypoint and lifecycle management."""

from __future__ import annotations

from contextlib import asynccontextmanager
import asyncio
from typing import AsyncGenerator

from fastapi import FastAPI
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
from backend.company.registry import CompanyRegistryService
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
from backend.cognitive.online_registry import OnlineModelRegistry
from backend.cognitive.router import ModelRouter
from backend.autonomous.health import ProjectHealthEngine
from backend.autonomous.impact import ChangeImpactEngine
from backend.autonomous.insights import ProactiveInsightEngine
from backend.autonomous.monitor import ProjectMonitorEngine
from backend.autonomous.scheduler import IntelligentScheduler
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
from backend.core.ws_auth import WSAuthMiddleware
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
        scheduler.recover_stale_jobs()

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
        project_orchestrator.resume_interrupted_milestones()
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
        app.state.company_registry = company_registry
        app.state.company_comms = company_comms
        app.state.company_orchestrator = company_orchestrator
        app.state.company_learning = company_learning
        app.state.company_training = company_training

        logger.info(
            "NEURON backend initialized",
            extra={"extra_data": {"applied_migrations": applied}},
        )
        try:
            yield
        finally:
            logger.info("Shutting down NEURON backend cleanly")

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
    app.add_middleware(WSAuthMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization", "X-CSRF-Token"],
    )

    register_exception_handlers(app)
    app.include_router(v1_router)
    app.include_router(coding_router)
    app.include_router(product_router)
    app.include_router(auth_router)
    app.include_router(updater_router)
    app.include_router(company_router)

    return app


app = create_app()
