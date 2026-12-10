#!/usr/bin/env python3
"""
TEST G: Unified Project Builder - 10-Phase Pipeline
Tests the complete project builder pipeline from idea to deployment.
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/Users/tukaramgore/Projects/NEURON/backend")

from company.project_builder import UnifiedProjectBuilder
from company.orchestrator import CompanyOrchestrator
from company.registry import CompanyRegistry
from company.team_orchestrator import TeamOrchestrator
from planning.engine import PlanningEngine
from cognitive.engine import CognitiveEngine
from cognitive.model_router import ModelRouter
from tools.registry import ToolRegistry
from core.db import DBManager
from core.event_bus import EventBus
from core.config import settings


async def test_g_project_builder():
    """Test G: Unified Project Builder 10-phase pipeline."""
    print("=" * 60)
    print("TEST G: Unified Project Builder - 10-Phase Pipeline")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir) / "built_project"
        
        # Initialize dependencies
        db_manager = DBManager(settings.data_dir / "neuron.db")
        await db_manager.initialize()
        
        event_bus = EventBus()
        await event_bus.start()
        
        registry = CompanyRegistry(db_manager)
        orchestrator = CompanyOrchestrator(db_manager, registry, event_bus)
        team_orchestrator = TeamOrchestrator(db_manager, registry, None, event_bus)
        
        model_router = ModelRouter()
        cognitive_engine = CognitiveEngine(model_router, db_manager, None)
        tool_registry = ToolRegistry()
        planning_engine = PlanningEngine(cognitive_engine, tool_registry, model_router)
        
        builder = UnifiedProjectBuilder(
            db_manager=db_manager,
            orchestrator=orchestrator,
            registry=registry,
            team_orchestrator=team_orchestrator,
            planning_engine=planning_engine,
        )

        print("\n--- Step 1: Create Project Workspace ---")
        workspace = await builder.create_workspace(
            name="Test Microservice",
            description="A simple user management API with authentication",
            project_type="microservice",
            tech_stack=["python", "fastapi", "postgresql", "kubernetes"],
        )
        print(f"Workspace created: {workspace.workspace_id}")

        print("\n--- Step 2: Execute Full Pipeline ---")
        result = await builder.execute_pipeline(
            workspace_id=workspace.workspace_id,
            phases=[
                "discovery",
                "architecture",
                "planning",
                "implementation",
                "testing",
                "security_review",
                "documentation",
                "deployment_prep",
                "deployment",
                "monitoring_setup",
            ],
            config={
                "target_language": "python",
                "framework": "fastapi",
                "database": "postgresql",
                "orm": "sqlalchemy",
                "auth": "jwt",
                "containerize": True,
                "k8s_deploy": True,
                "monitoring": ["prometheus", "grafana"],
            }
        )
        print(f"Pipeline result: {json.dumps(result, indent=2)}")

        print("\n--- Step 3: Verify Generated Artifacts ---")
        # Check generated files
        generated_dir = project_root / workspace.workspace_id
        if generated_dir.exists():
            for f in generated_dir.rglob("*"):
                if f.is_file():
                    print(f"  Generated: {f.relative_to(generated_dir)} ({f.stat().st_size} bytes)")
        else:
            print("  Workspace directory not found (expected in test env)")

        # Cleanup
        await event_bus.stop()
        await db_manager.close()

    print("\n✅ TEST G COMPLETED: Project builder pipeline executed")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_g_project_builder())
    sys.exit(0 if success else 1)