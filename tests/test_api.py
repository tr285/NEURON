"""Tests for FastAPI startup, health, resources, settings persistence, and error handling."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_endpoint_and_security_headers(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"

    data = resp.json()
    assert data["status"] == "healthy"
    assert data["service"] == "NEURON"
    assert data["offline_mode"] is True
    assert data["database"]["connected"] is True
    assert data["database"]["journal_mode"] == "wal"
    assert data["database"]["integrity_ok"] is True
    assert data["database"]["schema_version"] >= 2


def test_system_resources_endpoint_returns_real_metrics(client: TestClient) -> None:
    resp = client.get("/api/v1/system/resources")
    assert resp.status_code == 200
    data = resp.json()
    assert data["memory_total_mb"] > 0
    assert data["process_memory_mb"] > 0
    assert data["disk_total_gb"] > 0
    assert data["database_size_bytes"] > 0
    assert data["architecture"] != ""


def test_database_overview_and_combined_overview(client: TestClient) -> None:
    resp = client.get("/api/v1/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["health"]["status"] == "healthy"
    assert data["database"]["schema_version"] >= 2
    assert "projects" in data["database"]["table_counts"]
    assert data["resources"]["memory_total_mb"] > 0


def test_settings_read_and_update_persistence(client: TestClient) -> None:
    list_resp = client.get("/api/v1/settings")
    assert list_resp.status_code == 200
    items = list_resp.json()
    keys = {item["key"] for item in items}
    assert "theme" in keys

    update_resp = client.put("/api/v1/settings/max_cpu_threshold_percent", json={"value": "80"})
    assert update_resp.status_code == 200
    assert update_resp.json()["value"] == "80"

    verify_resp = client.get("/api/v1/settings")
    updated = next(i for i in verify_resp.json() if i["key"] == "max_cpu_threshold_percent")
    assert updated["value"] == "80"


def test_error_handling_404_and_422(client: TestClient) -> None:
    not_found = client.put("/api/v1/settings/does_not_exist", json={"value": "1"})
    assert not_found.status_code == 404
    body = not_found.json()
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"

    invalid = client.put("/api/v1/settings/theme", json={"value": ""})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
