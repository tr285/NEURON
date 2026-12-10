#!/usr/bin/env python3
"""
TEST G: Security audit and harden a codebase.

This test validates the autonomous workforce can:
1. Run SAST (static analysis) on codebase
2. Run dependency vulnerability scanning
3. Run DAST (dynamic analysis) on running service
4. Identify and remediate security issues
5. Verify fixes don't break functionality
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.tools.registry import tool_registry


async def run_test_g():
    """Run TEST G: Security audit and harden a codebase."""

    print("=" * 60)
    print("TEST G: Security audit and harden a codebase")
    print("=" * 60)

    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-g", default_limits)

    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    spec = ProjectSpec(
        name="Security Audit: Harden Web Application",
        description="""
        Perform comprehensive security audit on a FastAPI + React application:
        - SAST: Run bandit, semgrep, codeql on backend and frontend
        - SCA: Scan dependencies with safety, npm audit, osv-scanner
        - Secrets: Scan for hardcoded secrets with trufflehog, detect-secrets
        - DAST: Run OWASP ZAP against running application
        - RBAC: Verify role-based access control implementation
        - Remediate: Fix critical/high vulnerabilities
        - Verify: Re-scan to confirm fixes
        """,
        project_type=ProjectType.SECURITY_AUDIT,
        requirements={
            "sast": {
                "tools": ["bandit", "semgrep", "codeql"],
                "languages": ["python", "typescript"],
                "rulesets": ["owasp-top-10", "cwe-top-25"],
            },
            "sca": {
                "tools": ["safety", "npm_audit", "osv_scanner"],
                "registries": ["pypi", "npm"],
                "severity_threshold": "high",
            },
            "secrets": {
                "tools": ["trufflehog", "detect_secrets"],
                "scan_history": True,
            },
            "dast": {
                "tool": "owasp_zap",
                "scan_types": ["spider", "active_scan", "ajax_spider"],
                "authentication": "test_credentials",
            },
            "rbac": {
                "verify_roles": ["admin", "user", "viewer"],
                "verify_permissions": ["read", "write", "delete", "admin"],
                "test_cases": ["privilege_escalation", "idor", "auth_bypass"],
            },
            "remediation": {
                "auto_fix": ["dependency_updates", "config_hardening"],
                "manual_review": ["code_changes", "architecture_changes"],
            },
        },
        acceptance_criteria=[
            "SAST scan completes with findings categorized",
            "SCA scan identifies vulnerable dependencies",
            "Secrets scan finds no exposed secrets",
            "DAST scan completes without critical findings",
            "RBAC verification passes all test cases",
            "Critical/high vulnerabilities remediated",
            "Re-scan confirms fixes effective",
            "No functional regressions introduced",
            "Security report generated with recommendations",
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
        print("TEST G RESULT")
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
            print("✅ TEST G PASSED")
        else:
            print("❌ TEST G FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST G FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_g())
    sys.exit(0 if success else 1)