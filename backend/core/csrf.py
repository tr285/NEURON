"""CSRF protection middleware for state-changing endpoints."""

from __future__ import annotations

import secrets
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from starlette.types import ASGIApp


class CSRFMiddleware(BaseHTTPMiddleware):
    """CSRF validation middleware for state-changing endpoints."""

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
        """Generate a new CSRF token."""
        return secrets.token_urlsafe(32)

    def _get_token_from_request(self, request: Request) -> str | None:
        """Extract CSRF token from request header."""
        return request.headers.get(self.header_name)

    def _get_token_from_cookie(self, request: Request) -> str | None:
        """Extract CSRF token from request cookie."""
        return request.cookies.get(self.cookie_name)

    def _validate_token(self, request: Request) -> bool:
        """Validate CSRF token from header against cookie."""
        header_token = self._get_token_from_request(request)
        cookie_token = self._get_token_from_cookie(request)

        if not header_token or not cookie_token:
            return False

        # Use constant-time comparison
        return secrets.compare_digest(header_token, cookie_token)

    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip CSRF check for exempt methods
        if request.method in self.exempt_methods:
            response = await call_next(request)
            # Set CSRF token cookie for future requests
            if self.cookie_name not in request.cookies:
                token = self._generate_token()
                response.set_cookie(
                    key=self.cookie_name,
                    value=token,
                    httponly=True,
                    secure=False,  # Set to True in production with HTTPS
                    samesite="lax",
                    max_age=3600,  # 1 hour
                )
            return response

        # Validate CSRF token for state-changing methods
        if not self._validate_token(request):
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF token validation failed. Please refresh the page and try again."},
            )

        response = await call_next(request)

        # Refresh CSRF token cookie
        token = self._generate_token()
        response.set_cookie(
            key=self.cookie_name,
            value=token,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            max_age=3600,
        )

        return response