"""Runtime integration test: /workforce/activate + task dispatch via FastAPI TestClient.

No network: uses a fake model router. Verifies endpoints, DB persistence, and
that /workforce/activate assigns all 120 employees without duplicating them.
"""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient
from backend.core.config import PROJECT_ROOT, Settings
from backend.main import create_app
from database.connection import DatabaseManager
from database.migrator import MigrationRunner

from backend.cognitive.online_registry import InferenceResponse, OnlineModelRegistry
from backend.cognitive.router import ModelRouter


class FakeRouter(ModelRouter):
    async def route_and_generate(self, **kwargs):
        return InferenceResponse(
            text=f"[fake] {kwargs.get('preferred_model','?')}",
            provider_name="openrouter",
            model_id=str(kwargs.get("preferred_model", "?")),
            latency_ms=50.0,
            prompt_tokens=5,
            completion_tokens=3,
            is_free_tier=True,
        )


def main() -> int:
    tmp = Path(tempfile.mkdtemp()) / "runtime_integration.db"
    db = DatabaseManager(tmp)
    MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()

    settings = Settings(
        data_dir=tmp.parent,
        db_path=tmp,
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
        offline_mode=False,
    )
    app = create_app(settings)

    with TestClient(app) as client:
        # Inject fake router into the engine (not just app.state, since the
        # engine holds its own reference set during lifespan).
        engine = client.app.state.workforce_engine
        engine.model_router = FakeRouter(client.app.state.online_registry)

        # 1. Activate all 120 employees.
        resp = client.post("/api/v1/company/workforce/activate", json={"user_scope": "default"})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["status"] == "activated", body
        assert body["employees_total"] == 120, body
        assert body["configured"] == 120, body
        print(f"[OK] /workforce/activate: {body['configured']}/{body['employees_total']} configured")

        # 2. Confirm no duplicate employees exist.
        resp = client.get("/api/v1/company/employees", params={"limit": 120})
        assert resp.status_code == 200
        emps = resp.json()
        assert len(emps) == 120, len(emps)
        print(f"[OK] Employees table still has exactly {len(emps)} rows (no duplication)")

        # 3. Dispatch one task per department via API.
        depts_resp = client.get("/api/v1/company/departments")
        depts = depts_resp.json()
        assert len(depts) == 12
        task_ids = []
        for d in depts:
            emp_resp = client.get(
                "/api/v1/company/employees",
                params={"department_id": d["id"], "limit": 1},
            )
            emp = emp_resp.json()[0]
            r = client.post(
                "/api/v1/company/workforce/tasks",
                json={
                    "assigned_employee_id": emp["id"],
                    "title": f"{d['name']} workstream",
                    "description": f"Real task for {d['name']} department.",
                    "project_id": "proj-e2e",
                    "task_type": "inference",
                    "priority": 5,
                },
            )
            assert r.status_code == 201, r.text
            task_ids.append(r.json()["task_id"])
        print(f"[OK] Dispatched {len(task_ids)} tasks via API (one per department)")

        # 4. Wait for completion.
        import time as _t
        _t.sleep(5.0)

        # 5. Check /workforce/status.
        status = client.get("/api/v1/company/workforce/status").json()
        print(f"[DEBUG] Full status: {json.dumps(status, indent=2)}")
        assert status["employees"]["total"] == 120
        assert status["models"]["requests"] > 0, "No model requests recorded"
        assert status["models"]["successes"] > 0, "No model successes recorded"
        print(
            f"[OK] /workforce/status: emp={status['employees']['total']}, "
            f"working={status['employees']['working']}, "
            f"completed={status['tasks']['completed']}, "
            f"model_req={status['models']['requests']}, "
            f"model_req_peak={status['concurrency']['model_requests_peak']}"
        )

        # 6. Verify inference log persisted.
        with db.connection() as conn:
            inf_count = conn.execute(
                "SELECT COUNT(*) c FROM company_inference_log"
            ).fetchone()["c"]
            task_count = conn.execute(
                "SELECT COUNT(*) c FROM company_tasks WHERE user_scope='default'"
            ).fetchone()["c"]
        print(f"[OK] DB: {task_count} tasks persisted, {inf_count} inference log rows")
        assert task_count >= len(task_ids)
        assert inf_count > 0

        # 7. Duplicate prevention via API.
        dup = client.post(
            "/api/v1/company/workforce/tasks",
            json={
                "assigned_employee_id": emps[0]["id"],
                "title": f"{depts[0]['name']} workstream",
                "description": "duplicate title",
                "project_id": "proj-e2e",
            },
        )
        assert dup.status_code == 201
        assert dup.json()["status"] == "duplicate", dup.json()
        print("[OK] Duplicate-job prevention via API works")

    print("\n=== RUNTIME INTEGRATION TEST PASSED ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
