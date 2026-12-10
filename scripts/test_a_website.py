#!/usr/bin/env python3
"""
TEST A: Build a small working website from specification.

This test validates the Unified Project Builder can:
1. Parse a natural language specification
2. Plan the work (13-phase process)
3. Form a cross-functional team
4. Execute the build (frontend + backend)
5. Run tests and verify
6. Deploy and verify
"""

import asyncio
import json
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.autonomous.planning_engine import PlanningEngine
from backend.autonomous.team_orchestrator import TeamOrchestrator, TeamType
from backend.tools.registry import tool_registry
from backend.execution.sandbox import SandboxManager, ResourceLimits


async def run_test_a():
    """Run TEST A: Build a small working website from specification."""

    print("=" * 60)
    print("TEST A: Build a small working website from specification")
    print("=" * 60)

    # Initialize components
    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-a", default_limits)

    # Create project builder
    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    # Define the specification
    spec = ProjectSpec(
        name="Test Website - Task Manager",
        description="""
        Build a simple task management web application with:
        - Frontend: React + TypeScript + Vite
        - Backend: FastAPI + Python
        - Features:
          * User authentication (register, login, JWT)
          * CRUD operations for tasks (create, read, update, delete)
          * Task filtering (all, active, completed)
          * Responsive design with Tailwind CSS
        - Database: SQLite (file-based)
        - API: RESTful with OpenAPI docs
        """,
        project_type=ProjectType.FULL_STACK_WEB,
        requirements={
            "frontend": {
                "framework": "react",
                "language": "typescript",
                "build_tool": "vite",
                "styling": "tailwindcss",
            },
            "backend": {
                "framework": "fastapi",
                "language": "python",
                "database": "sqlite",
                "auth": "jwt",
            },
            "features": [
                "user_registration",
                "user_login",
                "jwt_authentication",
                "task_crud",
                "task_filtering",
                "responsive_design",
            ],
        },
        acceptance_criteria=[
            "User can register a new account",
            "User can login with credentials",
            "User can create a new task",
            "User can list all tasks",
            "User can mark task as complete/incomplete",
            "User can delete a task",
            "User can filter tasks (all/active/completed)",
            "API returns proper HTTP status codes",
            "Frontend builds without errors",
            "Backend starts and serves API docs at /docs",
        ],
    )

    print(f"\nProject: {spec.name}")
    print(f"Type: {spec.project_type.value}")
    print(f"Requirements: {json.dumps(spec.requirements, indent=2)}")
    print(f"\nAcceptance Criteria:")
    for i, criterion in enumerate(spec.acceptance_criteria, 1):
        print(f"  {i}. {criterion}")

    # Execute the project
    print("\n" + "-" * 60)
    print("Starting Unified Project Builder...")
    print("-" * 60)

    try:
        result = await project_builder.build_project(spec)

        print("\n" + "=" * 60)
        print("TEST A RESULT")
        print("=" * 60)
        print(f"Status: {result.status.value}")
        print(f"Project ID: {result.project_id}")
        print(f"Duration: {result.duration_seconds:.1f}s")
        print(f"Phases Completed: {len(result.phases_completed)}/10")
        print(f"Artifacts: {len(result.artifacts)}")
        print(f"Test Results: {result.test_results}")

        if result.errors:
            print(f"\nErrors ({len(result.errors)}):")
            for error in result.errors:
                print(f"  - {error}")

        if result.warnings:
            print(f"\nWarnings ({len(result.warnings)}):")
            for warning in result.warnings:
                print(f"  - {warning}")

        # Verify acceptance criteria
        print("\n" + "-" * 60)
        print("ACCEPTANCE CRITERIA VERIFICATION")
        print("-" * 60)

        # Check if artifacts exist
        project_path = f"/tmp/neuron-test-projects/{result.project_id}"
        if os.path.exists(project_path):
            print(f"✓ Project directory created: {project_path}")

            # Check frontend
            frontend_path = os.path.join(project_path, "frontend")
            if os.path.exists(frontend_path):
                print(f"✓ Frontend directory exists")
                if os.path.exists(os.path.join(frontend_path, "package.json")):
                    print(f"✓ Frontend package.json exists")
                if os.path.exists(os.path.join(frontend_path, "src")):
                    print(f"✓ Frontend src directory exists")

            # Check backend
            backend_path = os.path.join(project_path, "backend")
            if os.path.exists(backend_path):
                print(f"✓ Backend directory exists")
                if os.path.exists(os.path.join(backend_path, "main.py")):
                    print(f"✓ Backend main.py exists")
                if os.path.exists(os.path.join(backend_path, "requirements.txt")):
                    print(f"✓ Backend requirements.txt exists")

        # Overall result
        success = result.status.value == "completed"
        print("\n" + "=" * 60)
        if success:
            print("✅ TEST A PASSED")
        else:
            print("❌ TEST A FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST A FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_a())
    sys.exit(0 if success else 1)