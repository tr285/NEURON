"""Phase 9.7 Human Leadership Team & Digital Organization acceptance tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import PROJECT_ROOT, Settings
from backend.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        data_dir=tmp_path / "data",
        db_path=tmp_path / "data" / "neuron.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
        offline_mode=True,
    )
    app = create_app(settings)
    return TestClient(app)


def test_phase9_7_eleven_members_assets_and_hierarchy(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        # 1. All 11 members seeded without duplicates on restart
        ov = client.get("/api/v1/org/overview").json()
        assert ov["counts"]["total"] == 11
        assert ov["counts"]["humans"] == 5
        assert ov["counts"]["ai_agents"] == 6

        by_name = {e["name"]: e for e in ov["employees"]}
        assert by_name["TUKARAM"]["role"] == "CEO & Founder"
        assert by_name["TUKARAM"]["reports_to_name"] is None
        assert by_name["YASH"]["role"] == "Operations Manager"
        assert by_name["YASH"]["reports_to_name"] == "TUKARAM"
        assert by_name["VAISHU"]["reports_to_name"] == "YASH"
        assert by_name["SHRUSHTI"]["reports_to_name"] == "YASH"
        assert by_name["HARSHAL"]["reports_to_name"] == "YASH"

        # 2. Dedicated GLBs & reference paths exist
        repo_root = Path(__file__).resolve().parents[1]
        for name in ("TUKARAM", "YASH", "VAISHU", "SHRUSHTI", "HARSHAL"):
            emp = by_name[name]
            ref_path = repo_root / emp["reference_image_path"]
            glb_path = repo_root / "apps" / "desktop" / "public" / emp["character_asset_path"].lstrip("/")
            assert ref_path.exists(), f"Missing reference {ref_path}"
            assert glb_path.exists(), f"Missing GLB {glb_path}"

        # 3. Filters work
        humans = client.get("/api/v1/org/employees?employee_type=human").json()
        assert len(humans) == 5
        ais = client.get("/api/v1/org/employees?employee_type=ai_agent").json()
        assert len(ais) == 6
        dev = client.get("/api/v1/org/employees?department=Development").json()
        assert {e["name"] for e in dev} == {"VAISHU", "NOVA"}


def test_phase9_7_behavior_workstations_reports_meetings_and_security(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        # 1. Role-based actions & idle/complete states
        for emp_id, expected_state in (
            ("emp-vaishu", "Working"),
            ("emp-shrushti", "Researching"),
            ("emp-harshal", "Working"),
            ("emp-yash", "Reviewing"),
            ("emp-tukaram", "Reviewing"),
        ):
            res = client.post(f"/api/v1/org/employees/{emp_id}/action", json={"action": "work"})
            assert res.status_code == 200
            assert res.json()["world_state"] == expected_state

        idle_res = client.post("/api/v1/org/employees/emp-vaishu/action", json={"action": "idle"})
        assert idle_res.status_code == 200 and idle_res.json()["world_state"] == "Idle"
        comp_res = client.post("/api/v1/org/employees/emp-vaishu/action", json={"action": "complete"})
        assert comp_res.status_code == 200 and comp_res.json()["world_state"] == "Completed"

        # 2. Workstation role_panel data is genuine
        ws = client.get("/api/v1/lab/workstations").json()["workstations"]
        ws_by_name = {w["agent_name"]: w for w in ws}
        assert len(ws) == 11
        assert ws_by_name["VAISHU"]["role_panel"]["kind"] == "developer"
        assert ws_by_name["SHRUSHTI"]["role_panel"]["kind"] == "analyst"
        assert ws_by_name["HARSHAL"]["role_panel"]["kind"] == "recruiter"
        assert ws_by_name["YASH"]["role_panel"]["kind"] == "operations"
        assert ws_by_name["TUKARAM"]["role_panel"]["kind"] == "executive"

        # 3. Manager -> CEO report
        rep = client.post(
            "/api/v1/org/reports/manager-status",
            json={"prompt": "Yash, give me the organization status.", "speak": False},
        )
        assert rep.status_code == 200
        body = rep.json()
        assert body["prepared_by"] == "YASH"
        assert body["recipient"] == "TUKARAM"
        assert "5 human employees and 6 AI agents" in body["report_text"]

        # 4. Multi-participant meeting at collaboration_center
        mtg = client.post(
            "/api/v1/org/meetings",
            json={
                "title": "Phase 9.7 Executive Sync",
                "meeting_type": "executive",
                "called_by_id": "emp-tukaram",
                "participant_ids": ["emp-yash", "emp-vaishu", "emp-shrushti", "emp-harshal", "agent-orion"],
                "agenda": "Verify organization readiness",
            },
        )
        assert mtg.status_code == 201
        mtg_data = mtg.json()
        assert mtg_data["status"] == "completed"
        assert len(mtg_data["participants"]) == 6
        assert len(mtg_data["messages"]) >= 7

        # 5. Security boundary remains enforced (unapproved computer control blocked)
        ctrl = client.post(
            "/api/v1/lab/computer-control/action",
            json={"action_type": "click", "target_app": "Terminal", "target_control": "rm", "user_approved": False},
        )
        assert ctrl.status_code in (200, 403)
        if ctrl.status_code == 200:
            assert ctrl.json()["audit"][0]["status"] in ("blocked", "approval_required")
