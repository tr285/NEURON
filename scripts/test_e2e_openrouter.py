"""End-to-end acceptance test with REAL OpenRouter inference."""
from __future__ import annotations

import asyncio
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from backend.cognitive.online_registry import OnlineModelRegistry
from backend.cognitive.router import ModelRouter
from backend.company.employee_model_service import EmployeeModelService
from backend.company.registry import CompanyRegistryService
from backend.company.workforce_engine import (
    ConcurrentWorkforceEngine,
    TaskStatus,
    TaskType,
)
from backend.core.config import PROJECT_ROOT
from database.connection import DatabaseManager
from database.migrator import MigrationRunner

MODEL_ULTRA = "nvidia/nemotron-3-ultra-550b-a55b:free"
MODEL_FLINT = "recursive/flint-v1.1:free"
MODEL_LIGHTNING = "nvidia/nemotron-3.5-lightning:free"
MODEL_NANO = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"

MODEL_NANO = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"


async def main() -> int:
    tmp = Path(tempfile.mkdtemp()) / "e2e_openrouter.db"
    db = DatabaseManager(tmp)
    MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()

    reg = CompanyRegistryService(db_manager=db)
    emps = reg.list_employees("default", limit=120)
    assert len(emps) == 120
    depts = reg.list_departments("default")
    assert len(depts) == 12

    online_registry = OnlineModelRegistry(db_manager=db)
    ems = EmployeeModelService(
        db_manager=db, registry=reg, online_registry=online_registry
    )

    for e in emps:
        ems.assign_employee(employee_id=str(e["id"]), user_scope="default", is_active=True)
    print(f"[OK] All {len(emps)} employees activated with primary+fallback free models")

    engine = ConcurrentWorkforceEngine(
        db_manager=db,
        registry=reg,
        employee_model_service=ems,
        online_registry=online_registry,
        model_router=ModelRouter(online_registry),
        max_concurrent_workers=12,
        max_concurrent_model_requests=4,
    )
    await engine.start()

    project_id = "proj-e2e-openrouter"
    t0 = time.time()

    task_ids = []
    for d in depts:
        dept_emps = reg.list_employees("default", department_id=d["id"], limit=1)
        emp = dept_emps[0]
        r = await engine.dispatch_task(
            user_scope="default",
            assigned_employee_id=str(emp["id"]),
            title=f"{d['name']} workstream",
            description=f"Complete {d['name']} deliverable for project {project_id}.",
            project_id=project_id,
            task_type=TaskType.INFERENCE,
            priority=5,
        )
        assert r["status"] == "queued", r
        task_ids.append((str(emp["id"]), r["task_id"], d["id"]))
    print(f"[OK] Dispatched {len(task_ids)} tasks (one per department, real OpenRouter)")

    await asyncio.sleep(25.0)

    await asyncio.sleep(25.0)

    completed = 0
    failed = 0
    blocked = 0
    models_used = set()
    for emp_id, task_id, dept_id in task_ids:
        try:
            t = engine.get_task(task_id)
        except Exception:
            continue
        st = t["status"]
        if st == TaskStatus.COMPLETED:
            completed += 1
            if t.get("inference_requests"):
                for ir in t["inference_requests"]:
                    models_used.add(ir["model_id"])
        elif st == TaskStatus.FAILED:
            failed += 1
        elif st == TaskStatus.BLOCKED:
            blocked += 1

    elapsed = time.time() - t0
    status = engine.get_workforce_status("default")

    print(f"\n=== E2E RESULTS (elapsed={elapsed:.1f}s) ===")
    print(f"Employees total: {status['employees']['total']}")
    print(f"Employees working: {status['employees']['working']}")
    print(f"Employees idle: {status['employees']['idle']}")
    print(f"Tasks completed: {completed}/{len(task_ids)}")
    print(f"Tasks failed: {failed}")
    print(f"Tasks blocked: {blocked}")
    print(f"Model requests: {status['models']['requests']}")
    print(f"Model successes: {status['models']['successes']}")
    print(f"Model failures: {status['models']['failures']}")
    print(f"Employee-task concurrency peak: {status['concurrency']['employee_tasks_peak']}")
    print(f"Model-request concurrency peak: {status['concurrency']['model_requests_peak']}")
    print(f"Models actually used: {sorted(models_used)}")

    print(f"Models actually used: {sorted(models_used)}")

    collab_tasks = []
    chain = [
        ("dept-executive", "Software Architect", "Create technical architecture plan"),
        ("dept-engineering", "Backend Developer", "Implement APIs per architecture"),
        ("dept-engineering", "Frontend Developer", "Build UI interfaces"),
        ("dept-data", "Database Administrator", "Design schema and queries"),
        ("dept-security", "Application Security Engineer", "Review security risks"),
        ("dept-qa", "Automation Tester", "Execute test suite"),
        ("dept-operations", "DevOps Engineer", "Validate deployment"),
    ]
    prev_task_id = None
    for dept_id, role, title in chain:
        dept_emps = reg.list_employees("default", department_id=dept_id, limit=1)
        emp = next((e for e in dept_emps if e["role"] == role), dept_emps[0])
        r = await engine.dispatch_task(
            user_scope="default",
            assigned_employee_id=str(emp["id"]),
            title=title,
            description=f"Collaboration step: {title}",
            project_id=project_id,
            task_type=TaskType.INFERENCE,
            priority=7,
            depends_on=[prev_task_id] if prev_task_id else [],
            delegation_chain=[],
        )
        assert r["status"] == "queued", r
        collab_tasks.append((str(emp["id"]), r["task_id"]))
        prev_task_id = r["task_id"]
    print(f"[OK] Dispatched {len(collab_tasks)}-task collaboration chain")

    await asyncio.sleep(20.0)

    collab_completed = 0
    for emp_id, task_id in collab_tasks:
        try:
            t = engine.get_task(task_id)
            if t["status"] == TaskStatus.COMPLETED:
                collab_completed += 1
        except Exception:
            pass
    print(f"[OK] Collaboration chain completed: {collab_completed}/{len(collab_tasks)}")

    status2 = engine.get_workforce_status("default")
    print(f"\nFinal workforce status: employees={status2['employees']['total']}, "
          f"completed={status2['tasks']['completed']}, failed={status2['tasks']['failed']}")
    print(f"Model requests: {status2['models']['requests']}, successes: {status2['models']['successes']}")
    print(f"Employee-task concurrency peak: {status2['concurrency']['employee_tasks_peak']}")
    print(f"Model-request concurrency peak: {status2['concurrency']['model_requests_peak']}")
    print(f"(Employee-task concurrency != model-request concurrency: "
          f"{status2['concurrency']['employee_tasks_peak']} vs {status2['concurrency']['model_requests_peak']})")

    await engine.stop()

    assert status["employees"]["total"] == 120
    assert status["models"]["requests"] > 0, "No model requests were made"
    assert completed > 0, "No tasks completed"
    assert status["concurrency"]["model_requests_peak"] <= 4, "Model concurrency exceeded bound"
    assert status["concurrency"]["employee_tasks_peak"] <= 12, "Employee concurrency exceeded bound"

    with db.connection() as conn:
        paid = conn.execute(
            "SELECT COUNT(*) c FROM company_inference_log WHERE is_free_tier = 0"
        ).fetchone()["c"]
        assert paid == 0, f"Found {paid} non-free tier inference records!"
        inf_total = conn.execute(
            "SELECT COUNT(*) c FROM company_inference_log"
        ).fetchone()["c"]
    print(f"[OK] Free-only policy: {inf_total} inference records, {paid} paid (should be 0)")

    print("\n=== E2E ACCEPTANCE TEST PASSED ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
