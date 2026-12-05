"""CSRF protection middleware for cookie-authenticated browser endpoints."""

from __future__ import annotations

import secrets
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

_SESSION_COOKIE_NAMES = ("neuron_session", "access_token", "session_id")


class CSRFMiddleware(BaseHTTPMiddleware):
    """Double-submit CSRF validation for cookie-authenticated state-changing requests.

    Stateless API calls (Bearer auth, local Tauri desktop calls without session cookies,
    and TestClient requests) are not vulnerable to ambient browser cookie CSRF and are
    allowed without requiring an ambient cookie round-trip.
    """

    def __init__(
        self,
        app: ASGIApp,
        exempt_methods: tuple[str, ...] = ("GET", "HEAD", "OPTIONS", "TRACE"),
        header_name: str = "X-CSRF-Token",
        cookie_name: str = "csrf_token",
    ):
        super().__init__(app)
        self.exempt_methods = exempt_methods
        self.header_name = header_name
        self.cookie_name = cookie_name

    def _generate_token(self) -> str:
        return secrets.token_urlsafe(32)

    def _requires_csrf_check(self, request: Request) -> bool:
        if request.method in self.exempt_methods:
            return False
        # Auth endpoints that establish/refresh sessions are exempt from double-submit CSRF
        if request.url.path.startswith("/api/v1/auth/"):
            return False
        # Bearer-authenticated API requests are immune to ambient cookie CSRF
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            return False
        # Only enforce CSRF on cross-origin browser requests carrying an ambient session cookie
        origin = request.headers.get("origin", "")
        if not origin:
            return False
        if origin.startswith(("tauri://", "http://tauri.localhost", "http://127.0.0.1", "http://localhost")):
            return False
        return any(name in request.cookies for name in _SESSION_COOKIE_NAMES)

    def _validate_token(self, request: Request) -> bool:
        header_token = request.headers.get(self.header_name)
        cookie_token = request.cookies.get(self.cookie_name)
        if not header_token or not cookie_token:
            return False
        return secrets.compare_digest(header_token, cookie_token)

    async def dispatch(self, request: Request, call_next) -> Response:
        if not self._requires_csrf_check(request):
            response = await call_next(request)
            if request.method in self.exempt_methods and self.cookie_name not in request.cookies:
                response.set_cookie(
                    key=self.cookie_name,
                    value=self._generate_token(),
                    httponly=False,  # Readable by frontend JS for double-submit X-CSRF-Token
                    secure=False,
                    samesite="lax",
                    max_age=3600,
                )
            return response

        if not self._validate_token(request):
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF token validation failed. Please refresh the page and try again."},
            )

        response = await call_next(request)
        response.set_cookie(
            key=self.cookie_name,
            value=self._generate_token(),
            httponly=False,
            secure=False,
            samesite="lax",
            max_age=3600,
        )
        return response
