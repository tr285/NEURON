#!/usr/bin/env python3
"""
Master Test Runner for Phase 5 Acceptance Tests (TEST A-H).

Runs all acceptance tests and reports overall results.
"""

import asyncio
import sys
import os
import time

# Add scripts directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'scripts'))

from scripts.test_a_website import run_test_a
from scripts.test_b_feature import run_test_b
from scripts.test_c_debug import run_test_c
from scripts.test_d_ml import run_test_d
from scripts.test_e_game import run_test_e
from scripts.test_f_cloud import run_test_f
from scripts.test_g_security import run_test_g
from scripts.test_h_cross_dept import run_test_h


async def run_all_tests():
    """Run all acceptance tests and report results."""

    print("=" * 70)
    print("PHASE 5 ACCEPTANCE TEST SUITE (TEST A-H)")
    print("=" * 70)
    print()

    tests = [
        ("TEST A: Build Website", run_test_a),
        ("TEST B: Implement Feature", run_test_b),
        ("TEST C: Debug Failing Tests", run_test_c),
        ("TEST D: ML Pipeline", run_test_d),
        ("TEST E: Game Prototype", run_test_e),
        ("TEST F: Cloud Deployment", run_test_f),
        ("TEST G: Security Audit", run_test_g),
        ("TEST H: Cross-Department Project", run_test_h),
    ]

    results = {}
    total_start = time.time()

    for name, test_func in tests:
        print(f"\n{'=' * 70}")
        print(f"RUNNING: {name}")
        print(f"{'=' * 70}")

        start = time.time()
        try:
            success = await test_func()
            results[name] = {"success": success, "duration": time.time() - start, "error": None}
        except Exception as e:
            results[name] = {"success": False, "duration": time.time() - start, "error": str(e)}
            print(f"\n❌ {name} FAILED with exception: {e}")

        print(f"Duration: {results[name]['duration']:.1f}s")

    total_duration = time.time() - total_start

    # Print summary
    print("\n" + "=" * 70)
    print("PHASE 5 ACCEPTANCE TEST SUMMARY")
    print("=" * 70)
    print(f"Total Duration: {total_duration:.1f}s")
    print()

    passed = 0
    failed = 0

    for name, result in results.items():
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"  {status}  {name} ({result['duration']:.1f}s)")
        if result["error"]:
            print(f"         Error: {result['error']}")
        if result["success"]:
            passed += 1
        else:
            failed += 1

    print()
    print(f"Results: {passed} passed, {failed} failed out of {len(tests)} tests")

    if failed == 0:
        print("\n🎉 ALL TESTS PASSED! Phase 5 Acceptance Criteria Met.")
        return True
    else:
        print(f"\n⚠️  {failed} TEST(S) FAILED. Review implementation.")
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)