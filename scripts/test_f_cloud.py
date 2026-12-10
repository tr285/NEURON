#!/usr/bin/env python3
"""
TEST F: Deploy a containerized service with CI/CD.

This test validates the autonomous workforce can:
1. Create Dockerfile for a service
2. Set up Kubernetes deployment manifests
3. Configure CI/CD pipeline (GitHub Actions/GitLab CI)
4. Deploy and verify the service
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.tools.registry import tool_registry


async def run_test_f():
    """Run TEST F: Deploy a containerized service with CI/CD."""

    print("=" * 60)
    print("TEST F: Deploy a containerized service with CI/CD")
    print("=" * 60)

    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-f", default_limits)

    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    spec = ProjectSpec(
        name="Cloud Deployment: Microservice with CI/CD",
        description="""
        Deploy a containerized FastAPI microservice with full CI/CD:
        - Create optimized multi-stage Dockerfile
        - Write Kubernetes manifests (Deployment, Service, Ingress, ConfigMap, Secret)
        - Set up GitHub Actions CI/CD pipeline
        - CI: lint, test, build, scan, push to registry
        - CD: deploy to staging, run smoke tests, promote to prod
        - Configure health checks and readiness probes
        - Set up monitoring (Prometheus metrics endpoint)
        """,
        project_type=ProjectType.CLOUD_DEVOPS,
        requirements={
            "containerization": {
                "base_image": "python:3.11-slim",
                "multi_stage": True,
                "non_root_user": True,
                "health_check": True,
            },
            "kubernetes": {
                "manifests": ["deployment", "service", "ingress", "configmap", "secret", "hpa"],
                "replicas": 3,
                "resources": {"cpu": "100m", "memory": "128Mi"},
                "probes": ["liveness", "readiness", "startup"],
            },
            "ci_cd": {
                "platform": "github_actions",
                "stages": ["lint", "test", "build", "scan", "deploy_staging", "smoke_test", "deploy_prod"],
                "registry": "ghcr.io",
                "environments": ["staging", "production"],
            },
            "monitoring": {
                "prometheus_metrics": True,
                "health_endpoint": "/health",
                "metrics_endpoint": "/metrics",
            },
        },
        acceptance_criteria=[
            "Dockerfile builds without errors",
            "Image size < 200MB",
            "Kubernetes manifests are valid YAML",
            "Deployment creates 3 replicas",
            "Service exposes port 8000",
            "Ingress routes traffic correctly",
            "CI pipeline runs on push",
            "Tests execute in CI",
            "Security scan passes",
            "Staging deployment works",
            "Smoke tests pass",
            "Production deployment works",
            "Health checks respond correctly",
            "Prometheus metrics exposed",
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
        print("TEST F RESULT")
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
            print("✅ TEST F PASSED")
        else:
            print("❌ TEST F FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST F FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_f())
    sys.exit(0 if success else 1)