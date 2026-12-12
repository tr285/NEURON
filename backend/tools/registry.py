"""Tool Registry and Base Classes for Autonomous Employee Tools."""

from __future__ import annotations

import abc
import json
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolResult:
    """Result of a tool execution."""
    tool_id: str
    tool_name: str
    success: bool
    output: Any = None
    error: str | None = None
    execution_id: str = field(default_factory=lambda: f"tool-{uuid.uuid4().hex[:8]}")
    duration_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseTool(abc.ABC):
    """Base class for all autonomous employee tools."""

    def __init__(self, sandbox_executor: Any = None, project_root: str | None = None) -> None:
        self.sandbox = sandbox_executor
        self.project_root = project_root

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Unique tool identifier."""
        pass

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """Human-readable description of what the tool does."""
        pass

    @property
    @abc.abstractmethod
    def parameters_schema(self) -> dict[str, Any]:
        """JSON Schema for tool parameters."""
        pass

    @property
    def required_permissions(self) -> list[str]:
        """List of permission scopes required to use this tool."""
        return []

    @abc.abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """Execute the tool with given parameters."""
        pass

    def validate_params(self, params: dict[str, Any]) -> tuple[bool, str | None]:
        """Validate parameters against schema. Returns (valid, error_message)."""
        # Basic validation - can be extended with jsonschema
        required = self.parameters_schema.get("required", [])
        for req in required:
            if req not in params:
                return False, f"Missing required parameter: {req}"
        return True, None


class ToolRegistry:
    """Registry for all available tools with department/skill bindings."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}
        self._department_tools: dict[str, list[str]] = {}
        self._skill_tools: dict[str, list[str]] = {}

    def register(self, tool: BaseTool, departments: list[str] | None = None, skills: list[str] | None = None) -> None:
        """Register a tool with optional department/skill bindings."""
        self._tools[tool.name] = tool
        if departments:
            for dept in departments:
                self._department_tools.setdefault(dept, []).append(tool.name)
        if skills:
            for skill in skills:
                self._skill_tools.setdefault(skill, []).append(tool.name)

    def get(self, name: str) -> BaseTool | None:
        """Get tool by name."""
        return self._tools.get(name)

    def list_tools(self, department: str | None = None, skill: str | None = None) -> list[BaseTool]:
        """List tools, optionally filtered by department or skill."""
        if department:
            tool_names = self._department_tools.get(department, [])
            return [self._tools[n] for n in tool_names if n in self._tools]
        if skill:
            tool_names = self._skill_tools.get(skill, [])
            return [self._tools[n] for n in tool_names if n in self._tools]
        return list(self._tools.values())

    def get_tool_schemas(self, tool_names: list[str] | None = None) -> dict[str, dict[str, Any]]:
        """Get JSON schemas for tools (for LLM function calling)."""
        tools = tool_names or list(self._tools.keys())
        return {
            name: {
                "name": name,
                "description": self._tools[name].description,
                "parameters": self._tools[name].parameters_schema,
            }
            for name in tools
            if name in self._tools
        }


    def execute(self, tool_name: str, employee_id: str, tools_allowlist: list[str], **kwargs) -> ToolResult:
        """Execute a tool with allowlist enforcement.
        
        Args:
            tool_name: Name of the tool to execute
            employee_id: ID of the employee requesting execution
            tools_allowlist: List of tool names the employee is allowed to use
            **kwargs: Parameters to pass to the tool
            
        Returns:
            ToolResult from the tool execution, or error if not allowed
        """
        # Check allowlist
        if tool_name not in tools_allowlist:
            return ToolResult(
                tool_id=f"deny-{uuid.uuid4().hex[:8]}",
                tool_name=tool_name,
                success=False,
                error=f"Tool '{tool_name}' not in employee's allowlist. Allowed: {tools_allowlist}",
                metadata={"employee_id": employee_id, "denied": True, "allowlist": tools_allowlist},
            )

        tool = self.get(tool_name)
        if not tool:
            return ToolResult(
                tool_id=f"err-{uuid.uuid4().hex[:8]}",
                tool_name=tool_name,
                success=False,
                error=f"Tool '{tool_name}' not found in registry",
                metadata={"employee_id": employee_id},
            )

        # Validate parameters
        valid, error = tool.validate_params(kwargs)
        if not valid:
            return ToolResult(
                tool_id=f"val-{uuid.uuid4().hex[:8]}",
                tool_name=tool_name,
                success=False,
                error=f"Parameter validation failed: {error}",
                metadata={"employee_id": employee_id},
            )

        # Execute the tool
        try:
            return tool.execute(**kwargs)
        except Exception as e:
            return ToolResult(
                tool_id=f"exec-{uuid.uuid4().hex[:8]}",
                tool_name=tool_name,
                success=False,
                error=f"Tool execution failed: {e}",
                metadata={"employee_id": employee_id},
            )


# Global registry instance
tool_registry = ToolRegistry()