"""Phase 7 tests: Autonomous monitoring, impact, insights, health, scheduler, permissions, notifications, MCP."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import PROJECT_ROOT, Settings
from backend.core.exceptions import SecurityBoundaryError
from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.tools import NeuronMCPToolbox
from backend.security.autonomous import PermissionLevel


def test_autonomous_permissions_levels_and_audit_log(tmp_path: Path) -> None:
    settings = Settings(environment="test", db_path=tmp_path / "perm.db", data_dir=tmp_path)
    container = NeuronServiceContainer.create(settings)
    pm = container.permission_manager

    # Level 1 & 2 succeed
    assert pm.check_and_audit("incremental_change_check", PermissionLevel.LEVEL_1_READ_ONLY) is True
    assert pm.check_and_audit("memory_consolidation", PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE) is True

    # Level 3 blocked without explicit user approval, allowed with approval
    try:
        pm.check_and_audit("run_project_tests", PermissionLevel.LEVEL_3_APPROVAL_REQUIRED, user_approved=False)
        assert False, "Expected Level 3 block without approval"
    except SecurityBoundaryError:
        pass
    assert pm.check_and_audit("run_project_tests", PermissionLevel.LEVEL_3_APPROVAL_REQUIRED, user_approved=True) is True

    # Level 4 always forbidden even if user_approved=True
    try:
        pm.check_and_audit("exfiltrate_secrets", PermissionLevel.LEVEL_4_FORBIDDEN, user_approved=True)
        assert False, "Expected Level 4 block"
    except SecurityBoundaryError:
        pass

    logs = pm.list_audit_logs()
    assert len(logs) == 5


def test_monitoring_change_impact_maintenance_insights_health_and_notifications(
    client: TestClient, tmp_path: Path
) -> None:
    repo = tmp_path / "auto_repo"
    repo.mkdir()
    (repo / "models.py").write_text("class User:\n    pass\n", encoding="utf-8")
    (repo / "routes.py").write_text("from models import User\ndef get_user():\n    return User()\n", encoding="utf-8")

    pid = client.post("/api/v1/projects", json={"root_path": str(repo), "name": "AutoRepo"}).json()["id"]
    client.post(f"/api/v1/projects/{pid}/index", json={"sync": True})

    # Record an unverified issue so insights & notifications are triggered
    client.post(
        "/api/v1/issues",
        json={"project_id": pid, "title": "Missing rate limit", "description": "No rate limit on /login"},
    )

    # Modify models.py -> check-changes detects modification + verified_impact on routes.py
    (repo / "models.py").write_text("class User:\n    id: int = 1\n", encoding="utf-8")
    chg = client.post(f"/api/v1/autonomous/projects/{pid}/check-changes").json()
    assert chg["changes_count"] == 1
    assert chg["changes"][0]["impact_level"] == "verified_impact"
    assert "routes.py" in chg["changes"][0]["details"]["direct_dependents"]

    # Pause monitoring skips checks; resume restores
    client.post(f"/api/v1/autonomous/projects/{pid}/monitoring", json={"status": "paused"})
    paused_chk = client.post(f"/api/v1/autonomous/projects/{pid}/check-changes").json()
    assert paused_chk["skipped"] == "monitoring_paused"
    client.post(f"/api/v1/autonomous/projects/{pid}/monitoring", json={"status": "active"})

    # Run full maintenance (consolidate, sync graph, insights, health, notifications)
    maint = client.post(f"/api/v1/autonomous/projects/{pid}/maintain?sync=true").json()
    assert maint["status"] == "completed"
    assert len(maint["actions"]) >= 4

    insights = client.get(f"/api/v1/autonomous/projects/{pid}/insights").json()
    assert len(insights) >= 1

    health = client.get(f"/api/v1/autonomous/projects/{pid}/health").json()
    assert 0 <= health["health_score"] <= 100

    notifs = client.get("/api/v1/notifications").json()
    assert len(notifs) >= 1
    nid = notifs[0]["id"]
    upd_n = client.post(f"/api/v1/notifications/{nid}/status", json={"status": "read"}).json()
    assert upd_n["status"] == "read"

    # Audit log recorded
    audit = client.get("/api/v1/autonomous/audit", params={"project_id": pid}).json()
    assert len(audit) >= 3


def test_scheduler_recovery_cancellation_and_25_mcp_tools(client: TestClient, tmp_path: Path) -> None:
    settings = Settings(environment="test", db_path=tmp_path / "sched.db", data_dir=tmp_path)
    container = NeuronServiceContainer.create(settings)
    repo = tmp_path / "sched_repo"
    repo.mkdir()
    (repo / "main.py").write_text("x = 1\n", encoding="utf-8")
    proj = container.project_manager.register_project(repo, name="SchedRepo")
    pid = proj["id"]
    container.indexing_pipeline.run_index_sync(pid)

    # Simulate stale 'running' job before restart -> recover_stale_jobs marks it failed
    with container.db_manager.transaction() as conn:
        conn.execute(
            "INSERT INTO maintenance_jobs (id, project_id, job_type, status) VALUES ('stale-1', ?, 'full', 'running');",
            (pid,),
        )
    assert container.scheduler.recover_stale_jobs() == 1
    assert container.scheduler.get_job("stale-1")["status"] == "failed"

    # Cancellation
    job_id = container.scheduler._create_job(pid, "full", "test")
    cancelled = container.scheduler.cancel_job(job_id)
    assert cancelled["status"] == "cancelled"

    # Phase 7 MCP tools via toolbox
    tb = NeuronMCPToolbox(container)
    assert tb.neuron_run_knowledge_maintenance(pid)["status"] == "completed"
    assert tb.neuron_get_project_health(pid)["project_id"] == pid
    assert tb.neuron_get_monitoring_status(pid)["project_id"] == pid
    assert "insights" in tb.neuron_get_project_insights(pid)
    assert "changes" in tb.neuron_get_recent_changes(pid)
    assert "stale_memories" in tb.neuron_get_stale_knowledge(pid)
    assert "recommendations" in tb.neuron_get_recommended_actions(pid)
    assert tb.neuron_get_change_impact(pid, "main.py")["file_path"] == "main.py"

    # Verify live MCP stdio handshake discovers all 25+ tools
    hs = client.post("/api/v1/antigravity/test").json()
    assert hs["connected"] is True
    assert hs["tools_count"] >= 25
