#!/usr/bin/env python3
"""
TEST B: Implement a feature across frontend + backend + tests.

This test validates the autonomous workforce can:
1. Receive a feature request (e.g., "Add dark mode toggle")
2. Plan the implementation across multiple layers
3. Coordinate frontend and backend teams
4. Write tests for the feature
5. Verify the implementation works
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.tools.registry import tool_registry


async def run_test_b():
    """Run TEST B: Implement a feature across frontend + backend + tests."""

    print("=" * 60)
    print("TEST B: Implement a feature across frontend + backend + tests")
    print("=" * 60)

    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-b", default_limits)

    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    spec = ProjectSpec(
        name="Feature: Dark Mode Toggle",
        description="""
        Add a dark mode toggle to an existing React + FastAPI application.
        The feature should:
        - Frontend: Add a theme context/provider with toggle button in header
        - Backend: Add user preference storage for theme (light/dark/system)
        - Persist theme preference per user
        - Apply theme on page load from stored preference
        - Tests: Unit tests for theme context, integration tests for API
        """,
        project_type=ProjectType.FEATURE,
        requirements={
            "frontend": {
                "framework": "react",
                "language": "typescript",
                "feature": "dark_mode_toggle",
                "components": ["ThemeProvider", "ThemeToggle", "useTheme hook"],
            },
            "backend": {
                "framework": "fastapi",
                "language": "python",
                "feature": "user_theme_preference",
                "endpoints": [
                    "GET /api/user/preferences",
                    "PUT /api/user/preferences",
                ],
                "database": "user_preferences table",
            },
            "testing": {
                "frontend": ["theme_context_test", "theme_toggle_test"],
                "backend": ["preferences_api_test", "preferences_model_test"],
            },
        },
        acceptance_criteria=[
            "ThemeProvider wraps the application",
            "ThemeToggle button appears in header",
            "Clicking toggle switches between light/dark mode",
            "Theme persists across page reloads",
            "User preference stored in database",
            "API endpoints return correct data",
            "Frontend unit tests pass",
            "Backend integration tests pass",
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
        print("TEST B RESULT")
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
            print("✅ TEST B PASSED")
        else:
            print("❌ TEST B FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST B FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_b())
    sys.exit(0 if success else 1)