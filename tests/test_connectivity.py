"""Tests for frontend-backend CORS and Tauri origin connectivity."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_frontend_cors_preflight_allowed_origins(client: TestClient) -> None:
    """Verify Tauri and Vite dev origins are permitted via CORS preflight."""
    for origin in ("http://localhost:1420", "http://127.0.0.1:1420", "tauri://localhost"):
        res = client.options(
            "/api/v1/overview",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Content-Type, Accept",
            },
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == origin


def test_disallowed_origin_rejected_by_cors(client: TestClient) -> None:
    """Verify arbitrary external web origins are not granted CORS access."""
    res = client.options(
        "/api/v1/overview",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert res.headers.get("access-control-allow-origin") is None
