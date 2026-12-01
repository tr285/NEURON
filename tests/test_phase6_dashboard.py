"""Phase 6 tests: Dashboard summary, WebSocket live events, replay, and Phase 6 settings."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


def test_dashboard_summary_and_phase6_settings(client: TestClient, tmp_path: Path) -> None:
    repo = tmp_path / "dash_repo"
    repo.mkdir()
    (repo / "app.py").write_text("def hello():\n    return 'world'\n", encoding="utf-8")

    pid = client.post("/api/v1/projects", json={"root_path": str(repo), "name": "DashRepo"}).json()["id"]
    client.post(f"/api/v1/projects/{pid}/index", json={"sync": True})

    summary = client.get("/api/v1/dashboard/summary")
    assert summary.status_code == 200
    data = summary.json()
    assert data["counts"]["projects"] >= 1
    assert data["counts"]["files"] >= 1
    assert data["database"]["integrity_ok"] is True
    assert data["resources"]["memory_total_mb"] > 0

    settings_res = client.get("/api/v1/settings").json()
    keys = {s["key"] for s in settings_res}
    assert "global_shortcut" in keys
    assert "floating_always_on_top" in keys
    assert "default_context_budget" in keys

    upd = client.put("/api/v1/settings/global_shortcut", json={"value": "Alt+Shift+Space"})
    assert upd.status_code == 200
    assert upd.json()["value"] == "Alt+Shift+Space"


def test_websocket_live_events_and_reconnect_replay(client: TestClient, tmp_path: Path) -> None:
    repo = tmp_path / "ws_repo"
    repo.mkdir()
    (repo / "auth.py").write_text("def check_auth():\n    return True\n", encoding="utf-8")

    pid = client.post("/api/v1/projects", json={"root_path": str(repo), "name": "WsRepo"}).json()["id"]
    client.post(f"/api/v1/projects/{pid}/index", json={"sync": True})

    # Trigger context preparation -> emits context_prepared event to EventBus
    ctx = client.post(
        "/api/v1/intelligence/context",
        json={"task": "Check auth in WsRepo", "project_id": pid},
    )
    assert ctx.status_code == 200

    recent = client.get("/api/v1/events/recent").json()
    assert any(ev["event_type"] == "context_prepared" for ev in recent)

    # Connect WebSocket and verify replay from after_seq=0
    with client.websocket_connect("/api/v1/events/ws?after_seq=0") as ws:
        ev = ws.receive_json()
        assert "event_type" in ev
        assert "seq" in ev
