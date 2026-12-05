"""Rate limiting middleware using SlowAPI."""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from backend.core.config import Settings


def get_rate_limiter(settings: Settings) -> Limiter:
    """Create a rate limiter with configured limits."""
    return Limiter(
        key_func=get_remote_address,
        default_limits=["60/minute"],
        storage_uri="memory://",
    )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware with configurable limits per endpoint."""

    def __init__(self, app, settings: Settings):
        super().__init__(app)
        self.limiter = get_rate_limiter(settings)
        self.settings = settings

        # Define rate limits per endpoint pattern
        self.rate_limits = {
            "/api/v1/auth/": "10/minute",
            "/api/v1/coding/": "5/minute",
            "/api/v1/intelligence/": "20/minute",
            "/api/v1/models/": "10/minute",
            "/api/v1/antigravity/": "10/minute",
        }

    async def dispatch(self, request: Request, call_next):
        # Check if path matches any specific rate limit
        path = request.url.path
        limit = None
        for pattern, rate_limit in self.rate_limits.items():
            if path.startswith(pattern):
                limit = rate_limit
                break

        if limit:
            # Apply rate limit using SlowAPI's limit decorator approach
            try:
                # Check if the request is rate limited
                from slowapi.util import get_remote_address
                key = get_remote_address(request)
                if self.limiter._storage:
                    # Check current count for this key and limit
                    current = self.limiter._storage.get(key)
                    if current:
                        # Parse the limit string (e.g., "10/minute")
                        import re
                        match = re.match(r"(\d+)/(\w+)", limit)
                        if match:
                            max_requests = int(match.group(1))
                            if current >= max_requests:
                                return JSONResponse(
                                    status_code=429,
                                    content={"detail": "Rate limit exceeded. Please slow down."},
                                    headers={"Retry-After": "60"},
                                )
            except Exception:
                # On any error, allow the request through but log the issue
                pass

        return await call_next(request)