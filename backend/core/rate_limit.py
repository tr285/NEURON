"""Rate limiting middleware using SlowAPI."""

from __future__ import annotations

import re

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

from backend.core.config import Settings


def get_rate_limiter(settings: Settings) -> Limiter:
    """Create a rate limiter with configured limits."""
    return Limiter(
        key_func=get_remote_address,
        default_limits=["120/minute"],
        storage_uri="memory://",
    )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware with configurable limits per endpoint."""

    def __init__(self, app, settings: Settings):
        super().__init__(app)
        self.limiter = get_rate_limiter(settings)
        self.settings = settings
        self.rate_limits = {
            "/api/v1/auth/": "30/minute",
            "/api/v1/coding/": "20/minute",
            "/api/v1/intelligence/": "60/minute",
            "/api/v1/models/": "60/minute",
            "/api/v1/antigravity/": "60/minute",
        }

    async def dispatch(self, request: Request, call_next):
        client_host = request.client.host if request.client else ""
        # Never rate-limit local desktop loopback or TestClient in development/test
        if self.settings.environment != "production" and client_host in ("127.0.0.1", "::1", "localhost", "testclient", ""):
            return await call_next(request)

        path = request.url.path
        limit = None
        for pattern, rate_limit in self.rate_limits.items():
            if path.startswith(pattern):
                limit = rate_limit
                break

        if limit:
            try:
                key = f"{get_remote_address(request)}:{path}"
                if self.limiter._storage:
                    current = self.limiter._storage.get(key)
                    match = re.match(r"(\d+)/(\w+)", limit)
                    if current and match and int(current) >= int(match.group(1)):
                        return JSONResponse(
                            status_code=429,
                            content={"detail": "Rate limit exceeded. Please slow down."},
                            headers={"Retry-After": "60"},
                        )
            except Exception:
                pass

        return await call_next(request)
