"""Service container adapter connecting NEURON's Phases 1-4 engines to MCP."""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass

from backend.autonomous.health import ProjectHealthEngine
from backend.autonomous.impact import ChangeImpactEngine
from backend.autonomous.insights import ProactiveInsightEngine
from backend.autonomous.monitor import ProjectMonitorEngine
from backend.autonomous.scheduler import IntelligentScheduler
from backend.cognitive.engine import CognitiveIntelligenceEngine
from backend.collective.engine import CollectiveIntelligenceEngine
from backend.core.config import Settings, get_settings
from backend.core.resource_monitor import ResourceMonitor
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.memory.consolidation import MemoryConsolidationEngine
from backend.memory.service import MemoryEngine
from backend.reports.generator import TechnicalReportGenerator
from backend.search.retrieval import HybridRetrievalEngine
from backend.security.autonomous import AutonomousPermissionManager
from backend.world.simulation import WorldSimulationEngine
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


def configure_mcp_stderr_logging(level: str = "INFO") -> None:
    """Ensure all Python logging goes strictly to stderr so stdout stays pure MCP JSON-RPC."""
    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))


@dataclass
class NeuronServiceContainer:
    """Holds initialized NEURON services backed by SQLite."""

    settings: Settings
    db_manager: DatabaseManager
    migration_runner: MigrationRunner
    resource_monitor: ResourceMonitor
    project_manager: ProjectManager
    indexing_pipeline: IndexingPipeline
    memory_engine: MemoryEngine
    graph_engine: KnowledgeGraphEngine
    retrieval_engine: HybridRetrievalEngine
    cognitive_engine: CognitiveIntelligenceEngine
    report_generator: TechnicalReportGenerator
    permission_manager: AutonomousPermissionManager
    impact_engine: ChangeImpactEngine
    insight_engine: ProactiveInsightEngine
    health_engine: ProjectHealthEngine
    monitor_engine: ProjectMonitorEngine
    scheduler: IntelligentScheduler
    world_engine: WorldSimulationEngine
    collective_engine: CollectiveIntelligenceEngine

    @classmethod
    def create(cls, settings: Settings | None = None) -> NeuronServiceContainer:
        resolved = settings or get_settings()
        db_manager = DatabaseManager(resolved.db_path)
        migration_runner = MigrationRunner(db_manager, resolved.migrations_dir)
        migration_runner.apply_pending()

        resource_monitor = ResourceMonitor(resolved.data_dir)
        project_manager = ProjectManager(db_manager)
        indexing_pipeline = IndexingPipeline(db_manager)
        memory_engine = MemoryEngine(db_manager)
        graph_engine = KnowledgeGraphEngine(db_manager)
        retrieval_engine = HybridRetrievalEngine(db_manager, memory_engine, graph_engine)
        cognitive_engine = CognitiveIntelligenceEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            graph_engine=graph_engine,
            retrieval_engine=retrieval_engine,
            offline_mode=resolved.offline_mode,
        )
        report_generator = TechnicalReportGenerator(db_manager, project_manager)
        consolidation_engine = MemoryConsolidationEngine(db_manager, memory_engine)
        permission_manager = AutonomousPermissionManager(db_manager)
        impact_engine = ChangeImpactEngine(db_manager)
        insight_engine = ProactiveInsightEngine(db_manager)
        health_engine = ProjectHealthEngine(db_manager)
        monitor_engine = ProjectMonitorEngine(
            db_manager=db_manager,
            indexing_pipeline=indexing_pipeline,
            impact_engine=impact_engine,
            permission_manager=permission_manager,
        )
        scheduler = IntelligentScheduler(
            db_manager=db_manager,
            monitor_engine=monitor_engine,
            consolidation_engine=consolidation_engine,
            graph_engine=graph_engine,
            insight_engine=insight_engine,
            health_engine=health_engine,
            permission_manager=permission_manager,
        )
        world_engine = WorldSimulationEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            retrieval_engine=retrieval_engine,
            cognitive_engine=cognitive_engine,
            report_generator=report_generator,
            permission_manager=permission_manager,
        )
        collective_engine = CollectiveIntelligenceEngine(
            db_manager=db_manager,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            graph_engine=graph_engine,
            retrieval_engine=retrieval_engine,
            cognitive_engine=cognitive_engine,
            report_generator=report_generator,
            permission_manager=permission_manager,
        )

        return cls(
            settings=resolved,
            db_manager=db_manager,
            migration_runner=migration_runner,
            resource_monitor=resource_monitor,
            project_manager=project_manager,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            graph_engine=graph_engine,
            retrieval_engine=retrieval_engine,
            cognitive_engine=cognitive_engine,
            report_generator=report_generator,
            permission_manager=permission_manager,
            impact_engine=impact_engine,
            insight_engine=insight_engine,
            health_engine=health_engine,
            monitor_engine=monitor_engine,
            scheduler=scheduler,
            world_engine=world_engine,
            collective_engine=collective_engine,
        )
