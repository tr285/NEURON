#!/usr/bin/env python3
"""
Acceptance Test Runner - Executes all TEST A-H tests.
"""

import asyncio
import sys
import subprocess
import time
from pathlib import Path


TESTS = [
    ("TEST A: Minimal CI Pipeline", "test_a_minimal_ci.py"),
    ("TEST B: Security Scan & RBAC", "test_b_security_rbac.py"),
    ("TEST C: Game Dev Asset Pipeline", "test_c_gamedev.py"),
    ("TEST D: Cloud/DevOps Deployment", "test_d_cloud_devops.py"),
    ("TEST E: AI/Data Pipeline", "test_e_ai_data.py"),
    ("TEST F: Multi-Agent Collaboration", "test_f_multi_agent.py"),
    ("TEST G: Project Builder Pipeline", "test_g_project_builder.py"),
    ("TEST H: E2E Autonomous Objective", "test_h_e2e.py"),
]


async def run_test(test_name: str, script: str) -> tuple[bool, str]:
    """Run a single test and return (success, output)."""
    test_path = Path(__file__).parent / script
    if not test_path.exists():
        return False, f"Test script not found: {test_path}"

    print(f"\n{'='*60}")
    print(f"Running: {test_name}")
    print(f"{'='*60}")

    start = time.time()
    try:
        result = subprocess.run(
            [sys.executable, str(test_path)],
            capture_output=True,
            text=True,
            timeout=300,  # 5 minutes per test
            cwd=str(Path(__file__).parent.parent.parent)  # NEURON root
        )
        elapsed = time.time() - start
        
        output = result.stdout
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"
        
        if result.returncode == 0:
            return True, f"✅ PASSED ({elapsed:.1f}s)\n{output}"
        else:
            return False, f"❌ FAILED ({elapsed:.1f}s, exit code {result.returncode})\n{output}"
            
    except subprocess.TimeoutExpired:
        return False, f"❌ TIMEOUT (>{300}s)"
    except Exception as e:
        return False, f"❌ ERROR: {e}"


async def main():
    """Run all acceptance tests."""
    print("=" * 60)
    print("NEURON Phase 5 Acceptance Tests (TEST A-H)")
    print("=" * 60)
    
    results = []
    
    for test_name, script in TESTS:
        success, output = await run_test(test_name, script)
        results.append((test_name, success, output))
        print(output)
    
    # Summary
    print("\n" + "=" * 60)
    print("ACCEPTANCE TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, s, _ in results if s)
    total = len(results)
    
    for test_name, success, _ in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    else:
        print(f"\n⚠️ {total - passed} TEST(S) FAILED")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)