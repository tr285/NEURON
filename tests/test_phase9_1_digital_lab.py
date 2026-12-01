"""Phase 9.1 tests: Digital Twin, Neural Graph, Workstations, Voice, Mac Command Center, & Computer Control."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        db_path=tmp_path / "data" / "neuron.db",
        migrations_dir=Path(__file__).resolve().parent.parent / "database" / "migrations",
        offline_mode=True,
    )


def test_phase9_1_digital_twin_graph_sources_and_workstations(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    proj_dir = tmp_path / "lab_proj"
    proj_dir.mkdir()
    (proj_dir / "README.md").write_text("# Lab Project\n", encoding="utf-8")
    (proj_dir / "main.py").write_text("def run_lab():\n    return 42\n", encoding="utf-8")

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/projects",
            json={"name": "LabProj", "root_path": str(proj_dir), "description": "Digital lab test"},
        )
        assert reg.status_code == 201
        pid = reg.json()["id"]
        client.post(f"/api/v1/projects/{pid}/index", json={"incremental": False})

        # Run a collective objective so workstations have real task data
        client.post(
            "/api/v1/collective/objectives",
            json={"objective_text": "Analyze LabProj", "project_id": pid, "auto_start": True},
        )

        # Register & manage authorized Mac source
        src = client.post(
            "/api/v1/lab/sources",
            json={"source_type": "directory", "name": "LabDir", "path_or_identifier": str(proj_dir)},
        )
        assert src.status_code == 201
        sid = src.json()["id"]
        assert client.put(f"/api/v1/lab/sources/{sid}", json={"status": "paused"}).json()["status"] == "paused"
        assert client.put(f"/api/v1/lab/sources/{sid}", json={"status": "authorized"}).json()["status"] == "authorized"

        # Unsafe system directory rejected
        bad = client.post(
            "/api/v1/lab/sources",
            json={"source_type": "directory", "name": "Sys", "path_or_identifier": "/System"},
        )
        assert bad.status_code in (400, 403)

        # Sync & query 4-level Digital Twin graph
        sync = client.post("/api/v1/lab/twin/sync").json()
        assert sync["entities"] >= 8
        assert sync["relationships"] >= 7

        g4 = client.get("/api/v1/lab/graph?max_level=4").json()
        assert len(g4["nodes"]) >= 8
        detail = client.get(f"/api/v1/lab/graph/entities/{g4['nodes'][0]['id']}").json()
        assert "entity" in detail and "children" in detail

        # Workstations reflect real task execution
        ws = client.get("/api/v1/lab/workstations").json()["workstations"]
        assert len(ws) == 11
        assert any(w["task_status"] == "Completed" for w in ws)


def test_phase9_1_voice_command_center_and_computer_control(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))

    with TestClient(app) as client:
        # Voice settings & muted playback
        vs = client.put("/api/v1/lab/voice/settings", json={"enabled": False, "rate_wpm": 190}).json()
        assert vs["rate_wpm"] == 190
        sp = client.post(
            "/api/v1/lab/voice/speak",
            json={"agent_id": "agent-orion", "text": "Plan ready", "play_audio": False},
        ).json()
        assert sp["status"] == "muted"

        # Sequential allowlisted command
        seq = client.post(
            "/api/v1/lab/commands",
            json={"command": "Show running applications then pause agents", "auto_execute": False},
        ).json()
        assert len(seq["steps"]) == 2
        step1 = client.post(f"/api/v1/lab/commands/{seq['id']}/control", json={"action": "next"}).json()
        assert step1["steps"][0]["status"] == "executed"
        step2 = client.post(f"/api/v1/lab/commands/{seq['id']}/control", json={"action": "skip"}).json()
        assert step2["steps"][1]["status"] == "skipped"

        # Dangerous command requires approval
        danger = client.post(
            "/api/v1/lab/commands",
            json={"command": "delete all temporary files", "auto_execute": True},
        ).json()
        assert danger["requires_approval"] == 1
        assert danger["approval_status"] == "pending"

        # Computer control blocked when disabled
        blocked = client.post(
            "/api/v1/lab/computer-control/action",
            json={"action_type": "click", "target_app": "NEURON", "user_approved": True},
        )
        assert blocked.status_code == 403

        # Enable computer control & execute approved action
        en = client.put("/api/v1/lab/computer-control", json={"enabled": True}).json()
        assert en["session"]["enabled"] is True
        act = client.post(
            "/api/v1/lab/computer-control/action",
            json={"action_type": "verify", "target_app": "NEURON", "target_control": "btn", "user_approved": True},
        ).json()
        assert len(act["audit"]) >= 1
        assert act["audit"][0]["status"] == "verified"
