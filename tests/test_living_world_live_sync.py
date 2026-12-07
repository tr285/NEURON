"""End-to-end backend tests for Living World real-time employee state, direct task assignment, meetings, and WS sync."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


def test_living_world_direct_employee_task_and_execution_trace(client: TestClient) -> None:
    # Fetch an Engineering employee on Floor 9
    emps = client.get("/api/v1/company/employees?floor_number=9").json()
    assert len(emps) >= 1
    target = emps[0]
    before_completed = int(target["tasks_completed"])

    # Assign a real task directly to this employee
    res = client.post(
        f"/api/v1/company/employees/{target['id']}/assign",
        json={
            "task": "Review Living World 3D headquarters floor navigation and verify M1 8GB memory bounds.",
            "title": "Audit Floor 9 Navigation Bounds",
            "execute_async": False,
        },
    )
    assert res.status_code == 201, res.text
    proj = res.json()
    assert proj["status"] == "completed"
    assert len(proj["tasks"]) == 1
    assert proj["tasks"][0]["status"] == "completed"
    assert proj["tasks"][0]["assigned_employee_id"] == target["id"]
    assert len(proj["tasks"][0]["deliverable_text"] or "") > 40

    # Employee's completed count incremented and status returned cleanly to idle
    after = client.get(f"/api/v1/company/employees/{target['id']}").json()
    assert int(after["tasks_completed"]) == before_completed + 1
    assert after["status"] == "idle"

    # Real live events were emitted to EventBus
    events = client.get("/api/v1/events/recent").json()
    ev_types = [e["event_type"] for e in events]
    assert "company_task_started" in ev_types
    assert "company_task_completed" in ev_types


def test_living_world_department_and_executive_meetings_lifecycle(client: TestClient) -> None:
    # Convene a Floor 9 Engineering Department meeting
    meet_res = client.post(
        "/api/v1/company/meetings",
        json={
            "title": "Floor 9 Architecture Sync",
            "agenda": "Review collision boundaries, glass conference room occupancy, and real-time WS events.",
            "floor_number": 9,
            "duration_seconds": 180,
        },
    )
    assert meet_res.status_code == 201, meet_res.text
    meeting = meet_res.json()
    assert meeting["floor_number"] == 9
    assert meeting["room_type"] == "floor_conference"
    assert len(meeting["participant_ids"]) >= 2
    assert meeting["messages_count"] >= 2

    # Active meetings appear in /meetings/active and /dashboard, and participants are marked 'communicating'
    active = client.get("/api/v1/company/meetings/active").json()
    assert any(m["id"] == meeting["id"] for m in active)
    dash = client.get("/api/v1/company/dashboard").json()
    assert any(m["id"] == meeting["id"] for m in dash["active_meetings"])

    first_pid = meeting["participant_ids"][0]
    emp_during = client.get(f"/api/v1/company/employees/{first_pid}").json()
    assert emp_during["status"] == "communicating"

    # End meeting -> participants return to 'idle'
    end_res = client.post(f"/api/v1/company/meetings/{meeting['id']}/end")
    assert end_res.status_code == 200, end_res.text
    assert end_res.json()["ended"] is True

    emp_after = client.get(f"/api/v1/company/employees/{first_pid}").json()
    assert emp_after["status"] == "idle"
    assert client.get("/api/v1/company/meetings/active").json() == []
