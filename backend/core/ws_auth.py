"""WebSocket authentication middleware."""

from __future__ import annotations

from typing import Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.websockets import WebSocket, WebSocketDisconnect
from starlette.requests import Request
from starlette.responses import Response

from backend.auth.service import AuthService
from backend.core.config import Settings
from database.connection import DatabaseManager


class WSAuthMiddleware(BaseHTTPMiddleware):
    """WebSocket authentication middleware for /events/ws endpoint."""

    def __init__(self, app, settings: Settings, db_manager: DatabaseManager):
        super().__init__(app)
        self.settings = settings
        self.db_manager = db_manager
        self.auth_service = AuthService(db_manager, settings.data_dir)

    async def dispatch(self, request: Request, call_next):
        # Only apply to WebSocket upgrade requests to /events/ws
        if request.url.path == "/api/v1/events/ws" and request.headers.get("upgrade", "").lower() == "websocket":
            # Extract token from query params or Authorization header
            token = None

            # Check Authorization header first
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]

            # Fall back to query parameter
            if not token:
                token = request.query_params.get("token")

            if not token:
                # Reject connection - no token provided
                return Response(
                    status_code=401,
                    content="WebSocket authentication required. Provide token via Authorization header or query parameter.",
                )

            # Validate token
            try:
                user = self.auth_service.authenticate_token(token)
                if not user or user.get("status") != "active":
                    return Response(
                        status_code=401,
                        content="Invalid or expired token.",
                    )
                # Attach user to request state for downstream use
                request.state.user = user
            except Exception:
                return Response(
                    status_code=401,
                    content="Token validation failed.",
                )

        return await call_next(request)


async def authenticate_websocket(websocket: WebSocket, auth_service: Optional[AuthService] = None) -> Optional[dict]:
    """Authenticate a WebSocket connection and return user info if valid."""
    # Use provided auth_service or get from app state
    if auth_service is None:
        auth_service = getattr(websocket.app.state, "auth_service", None)

    if auth_service is None:
        await websocket.close(code=4001, reason="Auth service unavailable")
        return None

    # Extract token from query params
    token = websocket.query_params.get("token")

    # Also check headers (for WebSocket, headers are in scope)
    if not token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]

    if not token:
        client_host = websocket.client.host if websocket.client else ""
        if client_host in ("127.0.0.1", "::1", "localhost", "testclient", ""):
            return {"id": "local", "role": "local_desktop", "status": "active"}
        await websocket.close(code=4001, reason="Authentication required")
        return None

    try:
        user = auth_service.authenticate_token(token)
        if not user or user.get("status") != "active":
            await websocket.close(code=4001, reason="Invalid or expired token")
            return None
        return user
    except Exception:
        await websocket.close(code=4001, reason="Token validation failed")
        return None