#!/usr/bin/env python3
"""
TEST F: Multi-Agent Collaboration - Team Orchestration
Tests the team orchestrator with multiple agent teams working together.
"""

import asyncio
import json
import sys

sys.path.insert(0, "/Users/tukaramgore/Projects/NEURON/backend")

from company.team_orchestrator import TeamOrchestrator, TeamType
from company.registry import CompanyRegistry
from company.comms import CompanyComms
from core.event_bus import EventBus
from core.db import DBManager
from core.config import settings


async def test_f_multi_agent_collaboration():
    """Test F: Multi-Agent Collaboration with team orchestration."""
    print("=" * 60)
    print("TEST F: Multi-Agent Collaboration - Team Orchestration")
    print("=" * 60)

    # Initialize dependencies
    db_manager = DBManager(settings.data_dir / "neuron.db")
    await db_manager.initialize()
    
    event_bus = EventBus()
    await event_bus.start()
    
    registry = CompanyRegistry(db_manager)
    comms = CompanyComms(db_manager, event_bus)
    
    orchestrator = TeamOrchestrator(
        db_manager=db_manager,
        registry=registry,
        comms=comms,
        event_bus=event_bus,
    )

    print("\n--- Step 1: Create Engineering Team ---")
    eng_team = await orchestrator.create_team(
        team_type=TeamType.ENGINEERING,
        name="Platform Engineering",
        objective="Build and maintain core platform infrastructure",
        required_skills=["python", "kubernetes", "docker", "monitoring"],
        max_members=5,
    )
    print(f"Engineering team created: {eng_team.team_id}")
    print(f"Members: {len(eng_team.members)}")

    print("\n--- Step 2: Create QA Team ---")
    qa_team = await orchestrator.create_team(
        team_type=TeamType.QA,
        name="Quality Assurance",
        objective="Ensure platform reliability and quality",
        required_skills=["testing", "automation", "performance"],
        max_members=3,
    )
    print(f"QA team created: {qa_team.team_id}")
    print(f"Members: {len(qa_team.members)}")

    print("\n--- Step 3: Create DevOps Team ---")
    devops_team = await orchestrator.create_team(
        team_type=TeamType.DEVOPS,
        name="DevOps Operations",
        objective="Manage deployments and infrastructure",
        required_skills=["kubernetes", "terraform", "ci/cd", "monitoring"],
        max_members=4,
    )
    print(f"DevOps team created: {devops_team.team_id}")
    print(f"Members: {len(devops_team.members)}")

    print("\n--- Step 4: Execute Cross-Team Objective ---")
    objective = await orchestrator.execute_cross_team_objective(
        objective="Deploy new microservice with full CI/CD pipeline",
        teams=[eng_team.team_id, qa_team.team_id, devops_team.team_id],
        context={
            "service_name": "user-api",
            "language": "python",
            "framework": "fastapi",
            "database": "postgresql",
            "k8s_cluster": "production",
        }
    )
    print(f"Cross-team objective: {objective}")

    print("\n--- Step 5: Check Team Status ---")
    for team_id in [eng_team.team_id, qa_team.team_id, devops_team.team_id]:
        status = await orchestrator.get_team_status(team_id)
        print(f"Team {team_id} status: {json.dumps(status, indent=2)}")

    # Cleanup
    await event_bus.stop()
    await db_manager.close()

    print("\n✅ TEST F COMPLETED: Multi-agent collaboration executed")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_f_multi_agent_collaboration())
    sys.exit(0 if success else 1)