"""WebSocket authentication middleware."""

from __future__ import annotations

from typing import Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.websockets import WebSocket
from starlette.requests import Request
from starlette.responses import Response

from backend.auth.service import AuthService

LOCAL_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost", "testclient", ""})


def _is_local_dev_allowed(app: object, client_host: str) -> bool:
    state = getattr(app, "state", None)
    settings = getattr(state, "settings", None)
    env = str(getattr(settings, "environment", "development")).lower()
    return env != "production" and client_host in LOCAL_LOOPBACK_HOSTS


class WSAuthMiddleware(BaseHTTPMiddleware):
    """WebSocket authentication middleware for /events/ws endpoint.
    
    Uses the app state's auth_service (single instance) for token validation.
    """

    def __init__(self, app):
        super().__init__(app)
        # auth_service will be retrieved from app.state at request time

    async def dispatch(self, request: Request, call_next):
        # Only apply to WebSocket upgrade requests to /events/ws
        if request.url.path == "/api/v1/events/ws" and request.headers.get("upgrade", "").lower() == "websocket":
            # Get auth_service from app state (single instance)
            auth_service = getattr(request.app.state, "auth_service", None)
            if auth_service is None:
                return Response(
                    status_code=500,
                    content="Auth service not initialized.",
                )

            # Extract token from Authorization header, query params, or session cookie
            token = None
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:].strip()
            if not token:
                token = request.query_params.get("token")
            if not token:
                token = request.cookies.get("neuron_session")

            if not token:
                client_host = request.client.host if request.client else ""
                if _is_local_dev_allowed(request.app, client_host):
                    request.state.user = {"id": "local", "role": "owner", "status": "active"}
                    return await call_next(request)
                return Response(
                    status_code=401,
                    content="WebSocket authentication required. Provide token via Authorization header or query parameter.",
                )

            # Validate token
            try:
                user = auth_service.authenticate_token(token)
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
    """Authenticate a WebSocket connection and return user info if valid.
    
    Requires valid authentication token in production or remote hosts; permits local
    loopback desktop connections in development mode when no token is configured.
    """
    # Use provided auth_service or get from app state
    if auth_service is None:
        auth_service = getattr(websocket.app.state, "auth_service", None)

    if auth_service is None:
        await websocket.close(code=4001, reason="Auth service unavailable")
        return None

    # Extract token from query params, Authorization header, or session cookie
    token = websocket.query_params.get("token")
    if not token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
    if not token:
        token = websocket.cookies.get("neuron_session")

    if not token:
        client_host = websocket.client.host if websocket.client else ""
        if _is_local_dev_allowed(websocket.app, client_host):
            return {"id": "local", "role": "owner", "status": "active"}
        await websocket.close(code=4001, reason="Authentication required: provide token via query parameter or Authorization header")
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