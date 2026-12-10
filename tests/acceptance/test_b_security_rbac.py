#!/usr/bin/env python3
"""
TEST B: Security Scan & RBAC - Existing Repo
Tests security scanning and RBAC verification on an existing repository.
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/Users/tukaramgore/Projects/NEURON/backend")

from execution.sandbox import SandboxManager, ResourceLimits
from tools.registry import ToolRegistry
from tools.security import SecurityScanTool, RBACVerificationTool


async def test_b_security_rbac():
    """Test B: Security Scan & RBAC on existing repository."""
    print("=" * 60)
    print("TEST B: Security Scan & RBAC - Existing Repository")
    print("=" * 60)

    # Use the NEURON repo itself for testing
    project_root = Path("/Users/tukaramgore/Projects/NEURON")
    
    print(f"\nScanning project: {project_root}")

    limits = ResourceLimits(cpu_time=60, memory_mb=1024, disk_mb=500)
    sandbox = SandboxManager(limits)
    registry = ToolRegistry()

    registry.register(SecurityScanTool(sandbox))
    registry.register(RBACVerificationTool(sandbox))

    print("\n--- Step 1: Security Scan ---")
    security_tool = registry.get("security_scan")
    result = await security_tool.execute({
        "target_path": str(project_root / "backend"),
        "scan_types": ["secrets", "dependencies", "code_patterns"],
        "severity_threshold": "medium"
    })
    print(f"Security scan: {json.dumps(result, indent=2)}")

    print("\n--- Step 2: RBAC Verification ---")
    rbac_tool = registry.get("rbac_verification")
    result = await rbac_tool.execute({
        "policy_path": str(project_root / "backend" / "core" / "rbac.py"),
        "check_roles": ["admin", "developer", "viewer"],
        "check_permissions": ["read", "write", "execute", "admin"]
    })
    print(f"RBAC verification: {json.dumps(result, indent=2)}")

    print("\n✅ TEST B COMPLETED: Security scan and RBAC verification executed")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_b_security_rbac())
    sys.exit(0 if success else 1)