"""Mechanics test for the Concurrent Workforce Engine (mock router, no network).

Verifies:
  * All 120 employees exist & can be assigned models (activate).
  * Tasks dispatch to all 12 departments.
  * Bounded concurrency (employee-task vs model-request).
  * Duplicate prevention, circular-delegation prevention, cancellation.
  * Free-only policy enforcement.
  * Workforce status reporting.
"""
from __future__ import annotations

import asyncio
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from backend.cognitive.online_registry import InferenceResponse, OnlineModelRegistry
from backend.cognitive.router import ModelRouter, ModelUnavailableError
from backend.company.employee_model_service import EmployeeModelService
from backend.company.registry import CompanyRegistryService
from backend.company.workforce_engine import (
    ConcurrentWorkforceEngine,
    TaskStatus,
    TaskType,
)
from backend.core.config import PROJECT_ROOT
from backend.core.exceptions import NeuronError
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


class FakeRouter(ModelRouter):
    """Returns deterministic canned responses without calling OpenRouter."""

    async def route_and_generate(self, **kwargs):
        model = kwargs.get("preferred_model", "unknown")
        return InferenceResponse(
            text=f"[fake-completion] result for {model}",
            provider_name="openrouter",
            model_id=model,
            latency_ms=120.0,
            prompt_tokens=10,
            completion_tokens=5,
            is_free_tier=True,
        )

async def main() -> int:
    tmp = Path(tempfile.mkdtemp()) / "workforce_mechanics.db"
    db = DatabaseManager(tmp)
    MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()

    reg = CompanyRegistryService(db_manager=db)
    emps = reg.list_employees("default", limit=120)
    assert len(emps) == 120, f"Expected 120 employees, got {len(emps)}"
    print(f"[OK] 120 employees seeded ({len(reg.list_departments('default'))} departments)")

    online_registry = OnlineModelRegistry(db_manager=db)
    ems = EmployeeModelService(
        db_manager=db, registry=reg, online_registry=online_registry
    )

    # Activate all 120 employees (assign verified free models).
    activated = 0
    for e in emps:
        ems.assign_employee(employee_id=str(e["id"]), user_scope="default", is_active=True)
        activated += 1
    assert activated == 120
    print(f"[OK] All {activated} employees assigned primary+fallback free models")

    # Spot-check assignments: CEO should use Ultra, a dev should use Flint.
    ceo = ems.get_assignment("titan-emp-001", user_scope="default")
    assert ceo.primary_model_id == "nvidia/nemotron-3-ultra-550b-a55b:free", ceo.primary_model_id
    assert ceo.fallback_model_id != ceo.primary_model_id
    print(f"[OK] CEO primary={ceo.primary_model_id} fallback={ceo.fallback_model_id}")

    # Paid model rejected.
    try:
        ems.assign_employee(
            employee_id="titan-emp-001",
            user_scope="default",
            primary_model_id="openai/gpt-4o",
            fallback_model_id="nvidia/nemotron-3.5-lightning:free",
        )
        raise AssertionError("Paid model was not rejected!")
    except NeuronError as exc:
        assert exc.status_code in (403, 422), f"Expected 403/422, got {exc.status_code}"
        print(f"[OK] Paid/unknown model rejected (status {exc.status_code})")

    # Same primary+fallback rejected.
    try:
        ems.assign_employee(
            employee_id="titan-emp-002",
            user_scope="default",
            primary_model_id="nvidia/nemotron-3.5-lightning:free",
            fallback_model_id="nvidia/nemotron-3.5-lightning:free",
        )
        raise AssertionError("Identical primary/fallback was not rejected!")
    except NeuronError:
        print("[OK] Identical primary+fallback rejected")

    # Build engine with fake router.
    engine = ConcurrentWorkforceEngine(
        db_manager=db,
        registry=reg,
        employee_model_service=ems,
        online_registry=online_registry,
        model_router=FakeRouter(online_registry),
        max_concurrent_workers=8,
        max_concurrent_model_requests=4,
    )
    await engine.start()

    # Dispatch one task to a distinct employee in each of the 12 departments.
    depts = reg.list_departments("default")
    assert len(depts) == 12
    task_ids = []
    for d in depts:
        dept_emps = reg.list_employees("default", department_id=d["id"], limit=1)
        emp = dept_emps[0]
        r = await engine.dispatch_task(
            user_scope="default",
            assigned_employee_id=str(emp["id"]),
            title=f"{d['name']} workstream task",
            description=f"Independent workstream for {d['name']} on floor {d['floor_number']}.",
            project_id="proj-alpha",
            task_type=TaskType.INFERENCE,
            priority=5,
        )
        assert r["status"] == "queued", r
        task_ids.append(r["task_id"])
    print(f"[OK] Dispatched {len(task_ids)} tasks (one per department)")

    # Duplicate dispatch (same project + title) should be detected.
    dup = await engine.dispatch_task(
        user_scope="default",
        assigned_employee_id=str(emps[0]["id"]),
        title=f"{emps[0]['name']} duplicate task",
        description="dup",
        project_id="proj-alpha",
    )
    dup2 = await engine.dispatch_task(
        user_scope="default",
        assigned_employee_id=str(emps[0]["id"]),
        title=f"{emps[0]['name']} duplicate task",
        description="dup again",
        project_id="proj-alpha",
    )
    assert dup2["status"] == "duplicate", dup2
    print("[OK] Duplicate-job prevention works")

    # Wait for tasks to complete.
    await asyncio.sleep(2.0)
    completed = sum(1 for t in engine._tasks.values() if t.status == TaskStatus.COMPLETED)
    print(f"[OK] {completed}/{len(task_ids)} tasks completed (mock inference)")

    # Workforce status.
    status = engine.get_workforce_status("default")
    print(f"[OK] Workforce status: employees={status['employees']['total']}, "
          f"working={status['employees']['working']}, "
          f"model_requests={status['models']['requests']}, "
          f"model_successes={status['models']['successes']}, "
          f"emp_task_concurrency_peak={status['concurrency']['employee_tasks_peak']}, "
          f"model_req_concurrency_peak={status['concurrency']['model_requests_peak']}")
    assert status["employees"]["total"] == 120
    assert status["models"]["requests"] > 0
    assert status["models"]["successes"] > 0
    assert status["concurrency"]["model_requests_peak"] <= 4  # bounded
    assert status["concurrency"]["employee_tasks_peak"] <= 8  # bounded

    # Circular delegation rejection.
    try:
        await engine.dispatch_task(
            user_scope="default",
            assigned_employee_id=str(emps[0]["id"]),
            title="circular",
            description="circular test",
            delegation_chain=[str(emps[0]["id"])],
        )
        raise AssertionError("Circular delegation not rejected!")
    except NeuronError as exc:
        assert exc.status_code == 422
        print("[OK] Circular delegation rejected")

    # Cancellation — use a waiting-approval task so it's still cancellable.
    cancel_target = await engine.dispatch_task(
        user_scope="default",
        assigned_employee_id=str(emps[0]["id"]),
        title="cancel-me task",
        description="to be cancelled",
        project_id="proj-alpha",
        require_approval=True,
    )
    assert cancel_target["status"] == "queued"
    res = engine.cancel_task(cancel_target["task_id"], user_scope="default")
    assert res["cancelled"] is True, res
    print(f"[OK] Task cancellation works: {res}")

    await engine.stop()
    print("\n=== ALL WORKFORCE MECHANICS TESTS PASSED ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
