"""Local-first security boundaries: path validation, loopback checks, and HTTP headers."""

from __future__ import annotations

from pathlib import Path

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.core.exceptions import SecurityBoundaryError

BLOCKED_ROOT_PREFIXES: tuple[Path, ...] = (
    Path("/System"),
    Path("/Library"),
    Path("/private/etc"),
    Path("/private/var/db"),
    Path("/etc"),
    Path("/usr"),
    Path("/bin"),
    Path("/sbin"),
    Path("/dev"),
)

BLOCKED_HOME_SUBDIRS: tuple[str, ...] = (
    ".ssh",
    ".gnupg",
    ".aws",
    ".kube",
    "Library/Keychains",
)


def is_loopback_host(host: str) -> bool:
    """Return True if host is strictly a loopback address."""
    return host in {"127.0.0.1", "localhost", "::1"}


def validate_project_path(raw_path: str | Path) -> Path:
    """Validate that a candidate project path is safe, resolved, and non-system."""
    try:
        resolved = Path(raw_path).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise SecurityBoundaryError(
            "Project path does not exist or cannot be resolved.",
            details={"path": str(raw_path)},
        ) from exc

    if not resolved.is_dir():
        raise SecurityBoundaryError(
            "Project path must be an existing directory.",
            details={"path": str(resolved)},
        )

    for prefix in BLOCKED_ROOT_PREFIXES:
        if resolved == prefix or prefix in resolved.parents:
            raise SecurityBoundaryError(
                "Access to protected system directories is forbidden.",
                details={"path": str(resolved)},
            )

    home = Path.home().resolve()
    for subdir in BLOCKED_HOME_SUBDIRS:
        blocked = (home / subdir).resolve()
        if resolved == blocked or blocked in resolved.parents:
            raise SecurityBoundaryError(
                "Access to sensitive credential directories is forbidden.",
                details={"path": str(resolved)},
            )

    return resolved


class SecurityHeadersMiddleware:
    """Lightweight ASGI middleware adding defensive HTTP headers."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.extend(
                    [
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"cache-control", b"no-store"),
                    ]
                )
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_wrapper)
