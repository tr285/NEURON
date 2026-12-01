"""Safe Antigravity MCP configuration installer and validator."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from backend.core.config import PROJECT_ROOT

GLOBAL_CONFIG_PATH = Path.home() / ".gemini" / "config" / "mcp_config.json"


def get_workspace_config_path(workspace_root: Path | None = None) -> Path:
    root = (workspace_root or PROJECT_ROOT).resolve()
    return root / ".agents" / "mcp_config.json"


def build_neuron_server_entry(repo_root: Path | None = None) -> dict[str, Any]:
    """Build the verified stdio MCP server entry for NEURON."""
    root = (repo_root or PROJECT_ROOT).resolve()
    venv_python = root / ".venv" / "bin" / "python"
    command = str(venv_python) if venv_python.exists() else "python3"
    return {
        "command": command,
        "args": ["-m", "backend.integrations.antigravity.server"],
        "cwd": str(root),
    }


class AntigravityConfigInstaller:
    """Safely installs, validates, backs up, and removes NEURON MCP config."""

    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = (repo_root or PROJECT_ROOT).resolve()

    def resolve_target(
        self,
        scope: Literal["workspace", "global"] = "workspace",
        workspace_root: Path | None = None,
    ) -> Path:
        if scope == "global":
            return GLOBAL_CONFIG_PATH
        return get_workspace_config_path(workspace_root or self.repo_root)

    def inspect_status(
        self,
        scope: Literal["workspace", "global"] = "workspace",
        workspace_root: Path | None = None,
    ) -> dict[str, Any]:
        path = self.resolve_target(scope, workspace_root)
        exists = path.exists()
        installed = False
        valid_json = False
        entry: dict[str, Any] | None = None
        error: str | None = None

        if exists:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                valid_json = isinstance(data, dict)
                servers = data.get("mcpServers", {}) if isinstance(data, dict) else {}
                if isinstance(servers, dict) and "neuron" in servers:
                    installed = True
                    entry = servers["neuron"]
            except Exception as exc:
                error = str(exc)

        return {
            "scope": scope,
            "config_path": str(path),
            "exists": exists,
            "valid_json": valid_json,
            "neuron_installed": installed,
            "neuron_entry": entry,
            "expected_entry": build_neuron_server_entry(self.repo_root),
            "error": error,
        }

    def install(
        self,
        scope: Literal["workspace", "global"] = "workspace",
        workspace_root: Path | None = None,
    ) -> dict[str, Any]:
        """Preserve existing MCP servers, back up existing file, and merge NEURON entry."""
        path = self.resolve_target(scope, workspace_root)
        path.parent.mkdir(parents=True, exist_ok=True)

        backup_path: str | None = None
        data: dict[str, Any] = {}
        if path.exists():
            raw = path.read_text(encoding="utf-8")
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise ValueError(f"Existing config at {path} must be a JSON object.")
            data = parsed
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = path.with_name(f"{path.name}.bak.{ts}")
            shutil.copy2(path, backup)
            backup_path = str(backup)

        servers = data.get("mcpServers")
        if servers is None:
            servers = {}
        if not isinstance(servers, dict):
            raise ValueError("mcpServers in existing config must be a JSON object.")

        servers["neuron"] = build_neuron_server_entry(self.repo_root)
        data["mcpServers"] = servers

        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return {
            "installed": True,
            "config_path": str(path),
            "backup_path": backup_path,
            "entry": servers["neuron"],
        }

    def uninstall(
        self,
        scope: Literal["workspace", "global"] = "workspace",
        workspace_root: Path | None = None,
    ) -> dict[str, Any]:
        """Remove only the NEURON entry while preserving all other servers."""
        path = self.resolve_target(scope, workspace_root)
        if not path.exists():
            return {"removed": False, "config_path": str(path), "reason": "file_not_found"}

        data = json.loads(path.read_text(encoding="utf-8"))
        servers = data.get("mcpServers", {}) if isinstance(data, dict) else {}
        if not isinstance(servers, dict) or "neuron" not in servers:
            return {"removed": False, "config_path": str(path), "reason": "neuron_not_installed"}

        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = path.with_name(f"{path.name}.bak.{ts}")
        shutil.copy2(path, backup)

        del servers["neuron"]
        data["mcpServers"] = servers
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return {"removed": True, "config_path": str(path), "backup_path": str(backup)}
