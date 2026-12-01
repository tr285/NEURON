"""Security & permission guardrails for NEURON MCP tools."""

from __future__ import annotations

from typing import Any

from backend.core.exceptions import ResourceNotFoundError
from backend.indexing.projects import ProjectManager
from backend.integrations.antigravity.errors import MCPBridgeError
from backend.security.secrets import SecretDetector


class MCPPermissionGuard:
    """Enforces project authorization, path safety, and secret redaction for MCP."""

    def __init__(self, project_manager: ProjectManager) -> None:
        self.project_manager = project_manager
        self._secret_detector = SecretDetector()

    def ensure_project_authorized(self, project_id: str) -> dict[str, Any]:
        """Verify project_id refers to an explicitly registered NEURON project."""
        if not project_id or ".." in project_id or "\x00" in project_id:
            raise MCPBridgeError("INVALID_PROJECT_ID", "Invalid project identifier.")
        try:
            return self.project_manager.get_project(project_id)
        except ResourceNotFoundError as exc:
            raise MCPBridgeError(
                "UNAUTHORIZED_PROJECT",
                f"Project '{project_id}' is not registered in NEURON.",
                details={"project_id": project_id},
            ) from exc

    def validate_query_text(self, text: str, field_name: str = "query") -> str:
        """Validate text inputs against null bytes and empty strings."""
        if "\x00" in text:
            raise MCPBridgeError("INVALID_INPUT", f"Null byte not allowed in {field_name}.")
        cleaned = text.strip()
        if not cleaned:
            raise MCPBridgeError("INVALID_INPUT", f"{field_name} must not be empty.")
        return cleaned

    def sanitize_payload(self, value: Any) -> Any:
        """Recursively redact any accidental secret patterns from MCP text outputs."""
        if isinstance(value, str):
            scan = self._secret_detector.scan_text(value)
            if scan.has_secret:
                return f"[REDACTED_SECRET_CATEGORIES:{','.join(scan.categories)}]"
            return value
        if isinstance(value, list):
            return [self.sanitize_payload(v) for v in value]
        if isinstance(value, dict):
            return {k: self.sanitize_payload(v) for k, v in value.items()}
        return value
