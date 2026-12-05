"""Tests for Phase 15 AAA Living World backend commands, quality tiers, and meeting cleanup."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_world_quality_tiers_and_per_agent_commands(client: TestClient) -> None:
    # 1. New 4 quality tiers accepted cleanly via API & DB migration 015
    for tier in ("low", "medium", "high", "cinematic"):
        res = client.put("/api/v1/world/settings", json={"quality_preset": tier})
        assert res.status_code == 200, res.text
        assert res.json()["quality_preset"] == tier

    # 2. Pause & resume single agent; paused agent rejects command with 409
    p_res = client.post("/api/v1/world/agents/agent-atlas/pause")
    assert p_res.status_code == 200
    assert p_res.json()["is_paused"] == 1
    assert p_res.json()["state"] == "Waiting"

    blocked = client.post(
        "/api/v1/world/agents/agent-atlas/command",
        json={"action": "move", "location_id": "collaboration_center"},
    )
    assert blocked.status_code == 409

    r_res = client.post("/api/v1/world/agents/agent-atlas/resume")
    assert r_res.status_code == 200
    assert r_res.json()["is_paused"] == 0
    assert r_res.json()["state"] == "Idle"

    # 3. Command agent: move -> interact -> return_home -> assign_task
    mv = client.post(
        "/api/v1/world/agents/agent-atlas/command",
        json={"action": "move", "location_id": "collaboration_center"},
    )
    assert mv.status_code == 200
    assert mv.json()["current_location_id"] == "collaboration_center"

    inter = client.post(
        "/api/v1/world/agents/agent-aegis/command",
        json={"action": "interact", "location_id": "report_center"},
    )
    assert inter.status_code == 200
    assert inter.json()["state"] == "Reviewing"

    home = client.post(
        "/api/v1/world/agents/agent-atlas/command",
        json={"action": "return_home"},
    )
    assert home.status_code == 200
    assert home.json()["current_location_id"] == "research_district"
    assert home.json()["state"] == "Idle"

    task = client.post(
        "/api/v1/world/agents/agent-sage/command",
        json={"action": "assign_task", "objective": "Query architecture memories"},
    )
    assert task.status_code == 200
    assert task.json()["state"] == "Completed"
    assert "SAGE retrieved" in task.json()["status_message"]


def test_completed_organization_meeting_does_not_leave_agents_stuck_collaborating(client: TestClient) -> None:
    employees = client.get("/api/v1/org/employees").json()
    assert len(employees) >= 3
    called_by = employees[0]["id"]
    participant_ids = [e["id"] for e in employees[:3]]

    mtg = client.post(
        "/api/v1/org/meetings",
        json={
            "title": "Architecture Sync",
            "meeting_type": "technical",
            "called_by_id": called_by,
            "participant_ids": participant_ids,
            "agenda": "Review Living World upgrades",
        },
    )
    assert mtg.status_code == 201, mtg.text
    assert mtg.json()["status"] == "completed"

    world_agents = client.get("/api/v1/world/agents").json()
    stuck = [a for a in world_agents if a["state"] == "Collaborating"]
    assert stuck == [], f"Agents stuck in Collaborating after completed meeting: {stuck}"
