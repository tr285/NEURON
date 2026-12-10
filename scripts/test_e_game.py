#!/usr/bin/env python3
"""
TEST E: Create a playable game prototype (Godot/Unity).

This test validates the autonomous workforce can:
1. Detect game engine in a project
2. Create a playable game prototype
3. Build and export the game
4. Verify the build works
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.tools.registry import tool_registry


async def run_test_e():
    """Run TEST E: Create a playable game prototype."""

    print("=" * 60)
    print("TEST E: Create a playable game prototype (Godot/Unity)")
    print("=" * 60)

    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-e", default_limits)

    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    spec = ProjectSpec(
        name="Game Prototype: 2D Platformer",
        description="""
        Create a playable 2D platformer game prototype in Godot:
        - Player character with movement (left/right, jump)
        - Platform physics (solid ground, moving platforms)
        - Collectible items (coins, gems)
        - Enemy AI (patrol, chase player)
        - Level design with 3 levels
        - UI: score, lives, level indicator
        - Win/lose conditions
        - Export as HTML5 for web play
        """,
        project_type=ProjectType.GAME_DEV,
        requirements={
            "engine": "godot",
            "version": "4.x",
            "language": "gdscript",
            "genre": "2d_platformer",
            "features": [
                "player_movement",
                "platform_physics",
                "collectibles",
                "enemy_ai",
                "level_design",
                "ui_hud",
                "win_lose_conditions",
                "html5_export",
            ],
            "assets": {
                "sprites": "programmatic_or_placeholder",
                "audio": "generated_or_placeholder",
            },
        },
        acceptance_criteria=[
            "Godot project creates without errors",
            "Player can move and jump",
            "Platforms are solid and functional",
            "Collectibles increase score",
            "Enemies patrol and damage player",
            "3 levels load and are playable",
            "UI shows score, lives, level",
            "Game over and win screens work",
            "HTML5 export builds successfully",
            "Exported game runs in browser",
        ],
    )

    print(f"\nProject: {spec.name}")
    print(f"Type: {spec.project_type.value}")

    print("\n" + "-" * 60)
    print("Starting Unified Project Builder...")
    print("-" * 60)

    try:
        result = await project_builder.build_project(spec)

        print("\n" + "=" * 60)
        print("TEST E RESULT")
        print("=" * 60)
        print(f"Status: {result.status.value}")
        print(f"Project ID: {result.project_id}")
        print(f"Duration: {result.duration_seconds:.1f}s")
        print(f"Phases Completed: {len(result.phases_completed)}/10")

        if result.errors:
            print(f"\nErrors ({len(result.errors)}):")
            for error in result.errors:
                print(f"  - {error}")

        success = result.status.value == "completed"
        print("\n" + "=" * 60)
        if success:
            print("✅ TEST E PASSED")
        else:
            print("❌ TEST E FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST E FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_e())
    sys.exit(0 if success else 1)