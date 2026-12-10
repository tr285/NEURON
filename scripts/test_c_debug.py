#!/usr/bin/env python3
"""
TEST C: Debug and fix a failing test suite in an existing repo.

This test validates the autonomous workforce can:
1. Clone/analyze an existing repository with failing tests
2. Identify the root cause of failures
3. Apply fixes to make tests pass
4. Verify the fix doesn't break other functionality
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.tools.registry import tool_registry


async def run_test_c():
    """Run TEST C: Debug and fix a failing test suite."""

    print("=" * 60)
    print("TEST C: Debug and fix a failing test suite in an existing repo")
    print("=" * 60)

    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-c", default_limits)

    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    spec = ProjectSpec(
        name="Bug Fix: Failing Test Suite",
        description="""
        Given a Python FastAPI project with a failing test suite:
        - Analyze the test failures
        - Identify root causes (bugs in code, outdated tests, missing dependencies)
        - Fix the code and/or tests to make all tests pass
        - Ensure no regressions introduced
        """,
        project_type=ProjectType.BUG_FIX,
        requirements={
            "repository": {
                "type": "python_fastapi",
                "test_framework": "pytest",
                "issues": [
                    "test_auth.py: test_login_expired_token - token expiration logic bug",
                    "test_tasks.py: test_create_task_unauthorized - missing auth middleware",
                    "test_tasks.py: test_task_filtering - incorrect query parameter handling",
                ],
            },
            "fixes_required": [
                "Fix JWT token expiration validation",
                "Add authentication middleware to protected routes",
                "Fix task filtering query parameters",
            ],
        },
        acceptance_criteria=[
            "All tests in test_auth.py pass",
            "All tests in test_tasks.py pass",
            "No new test failures introduced",
            "Code changes are minimal and focused",
            "Root cause documented for each fix",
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
        print("TEST C RESULT")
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
            print("✅ TEST C PASSED")
        else:
            print("❌ TEST C FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST C FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_c())
    sys.exit(0 if success else 1)