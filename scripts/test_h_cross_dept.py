#!/usr/bin/env python3
"""
TEST H: Cross-department project with 3+ departments collaborating.

This test validates the autonomous workforce can:
1. Form a cross-functional team from multiple departments
2. Coordinate work across Engineering, Design, QA, Product
3. Manage dependencies and handoffs between teams
4. Deliver a complete feature end-to-end
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.tools.registry import tool_registry
from backend.autonomous.team_orchestrator import TeamOrchestrator, TeamType


async def run_test_h():
    """Run TEST H: Cross-department project with 3+ departments."""

    print("=" * 60)
    print("TEST H: Cross-department project with 3+ departments collaborating")
    print("=" * 60)

    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-h", default_limits)

    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    spec = ProjectSpec(
        name="Cross-Department: Analytics Dashboard Feature",
        description="""
        Build an analytics dashboard feature requiring collaboration across 4 departments:
        
        Engineering (dept-engineering, F1):
        - Backend API for analytics data aggregation
        - Real-time WebSocket for live updates
        - Database queries optimization
        
        AI Research (dept-ai-research, F8):
        - ML model for anomaly detection in metrics
        - Predictive analytics for trends
        - Model training and evaluation pipeline
        
        Product Design (dept-product-design, F3):
        - Dashboard UI/UX design
        - Data visualization components (charts, graphs)
        - Responsive layout for desktop/mobile
        
        QA (dept-qa, F4):
        - Test strategy and test plans
        - Automated E2E tests for dashboard
        - Performance testing for real-time updates
        - Accessibility testing (WCAG 2.1 AA)
        
        Coordination:
        - Daily standups via company comms
        - Shared specification document
        - Dependency tracking between teams
        - Integration checkpoints
        """,
        project_type=ProjectType.CROSS_DEPARTMENT,
        requirements={
            "team_composition": {
                "team_type": "feature_squad",
                "departments": [
                    "dept-engineering",
                    "dept-ai-research", 
                    "dept-product-design",
                    "dept-qa",
                ],
                "roles_per_dept": 2,
            },
            "engineering_deliverables": [
                "analytics_api",
                "websocket_server",
                "query_optimization",
            ],
            "ai_research_deliverables": [
                "anomaly_detection_model",
                "trend_prediction_model",
                "model_evaluation_report",
            ],
            "design_deliverables": [
                "dashboard_mockups",
                "chart_components",
                "responsive_layout",
                "design_system_tokens",
            ],
            "qa_deliverables": [
                "test_plan",
                "e2e_tests",
                "performance_tests",
                "accessibility_audit",
            ],
            "integration_points": [
                "api_contract_review",
                "model_api_integration",
                "ui_component_handoff",
                "test_environment_setup",
            ],
        },
        acceptance_criteria=[
            "Cross-functional team formed with 4 departments",
            "Engineering delivers analytics API with WebSocket",
            "AI Research delivers trained models with evaluation",
            "Design delivers dashboard UI components",
            "QA delivers test suite with >90% coverage",
            "All integration points verified",
            "Dashboard renders correctly with live data",
            "Anomaly detection works in real-time",
            "Performance meets SLA (<200ms API, <100ms WS)",
            "Accessibility audit passes WCAG 2.1 AA",
            "End-to-end demo works across all components",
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
        print("TEST H RESULT")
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
            print("✅ TEST H PASSED")
        else:
            print("❌ TEST H FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST H FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_h())
    sys.exit(0 if success else 1)