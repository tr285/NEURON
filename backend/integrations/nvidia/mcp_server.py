"""NVIDIA NIM Direct MCP Server for Google Antigravity (local STDIO transport)."""

from __future__ import annotations

import asyncio
import sys
from typing import Any

from mcp.server.mcpserver import MCPServer

from backend.integrations.antigravity.context_adapter import configure_mcp_stderr_logging
from backend.integrations.nvidia.client import NvidiaError, NvidiaNIMClient, NvidiaNetworkError, redact_secret
from backend.integrations.nvidia.registry import NvidiaModelRegistry


class NvidiaMCPToolbox:
    """Implements the 8 NVIDIA NIM MCP tools with secret redaction and model fallback."""

    def __init__(
        self,
        client: NvidiaNIMClient | None = None,
        registry: NvidiaModelRegistry | None = None,
    ) -> None:
        self.client = client or NvidiaNIMClient()
        self.registry = registry or NvidiaModelRegistry(client=self.client)

    async def _chat_with_fallback(
        self,
        *,
        task_type: str,
        preferred_model: str | None,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        max_attempts: int = 6,
    ) -> dict[str, Any]:
        last_err: Exception | None = None
        pref = preferred_model
        for _ in range(max_attempts):
            selected = await self.registry.select_model(task_type=task_type, preferred_model=pref)
            pref = None
            try:
                return await self.client.chat_completion(
                    model=selected.model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except NvidiaNetworkError as exc:
                self.registry.mark_unavailable(selected.model_id)
                last_err = exc
                continue
            except NvidiaError as exc:
                if exc.status_code in (400, 404, 422):
                    self.registry.mark_unavailable(selected.model_id)
                    last_err = exc
                    continue
                raise
        raise last_err or NvidiaError("No responsive NVIDIA NIM chat model found.")

    async def nvidia_list_models(
        self,
        coding_only: bool = False,
        reasoning_only: bool = False,
    ) -> dict[str, Any]:
        """Dynamically list available NVIDIA NIM models from /models."""
        models = await self.registry.refresh()
        filtered = self.registry.list_cached(coding_only=coding_only, reasoning_only=reasoning_only)
        return {
            "provider": "nvidia",
            "base_url": self.client.base_url,
            "total_discovered": len(models),
            "count": len(filtered),
            "models": [m.to_dict() for m in filtered],
        }

    async def nvidia_chat(
        self,
        prompt: str,
        model: str | None = None,
        system_prompt: str = "You are a helpful engineering assistant.",
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        """Send a chat completion request to an NVIDIA NIM model."""
        result = await self._chat_with_fallback(
            task_type="general",
            preferred_model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return {
            "provider": "nvidia",
            "model": result["model"],
            "content": result["content"],
            "usage": result["usage"],
        }

    async def nvidia_code_review(
        self,
        code: str,
        language: str = "python",
        focus: str = "bugs, security, performance, and maintainability",
        model: str | None = None,
    ) -> dict[str, Any]:
        """Review source code using an NVIDIA NIM coding/reasoning model."""
        prompt = (
            f"Perform a thorough code review for this {language} snippet focusing on {focus}.\n"
            f"Return concrete findings with severity and suggested fixes.\n\n```{language}\n{code}\n```"
        )
        result = await self._chat_with_fallback(
            task_type="coding",
            preferred_model=model,
            messages=[
                {"role": "system", "content": "You are a principal software & security reviewer."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=1500,
        )
        return {"model": result["model"], "review": result["content"], "usage": result["usage"]}

    async def nvidia_generate_code(
        self,
        specification: str,
        language: str = "python",
        model: str | None = None,
    ) -> dict[str, Any]:
        """Generate code proposal via NVIDIA NIM (read-only proposal; requires user approval to apply)."""
        result = await self._chat_with_fallback(
            task_type="coding",
            preferred_model=model,
            messages=[
                {
                    "role": "system",
                    "content": f"Generate clean, production-grade {language} code with concise docstrings.",
                },
                {"role": "user", "content": specification},
            ],
            temperature=0.15,
            max_tokens=2000,
        )
        return {
            "model": result["model"],
            "language": language,
            "requires_user_approval_to_write": True,
            "generated_code": result["content"],
            "usage": result["usage"],
        }

    async def nvidia_debug_code(
        self,
        code: str,
        error_message: str,
        language: str = "python",
        model: str | None = None,
    ) -> dict[str, Any]:
        """Diagnose an error and propose a minimal fix using NVIDIA NIM."""
        prompt = (
            f"Debug this {language} code.\n\nError:\n{error_message}\n\nCode:\n```{language}\n{code}\n```"
        )
        result = await self._chat_with_fallback(
            task_type="coding",
            preferred_model=model,
            messages=[
                {"role": "system", "content": "You are a senior debugging engineer. Identify root cause and fix."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=1500,
        )
        return {"model": result["model"], "diagnosis": result["content"], "usage": result["usage"]}

    async def nvidia_explain_repository(
        self,
        summary_context: str,
        question: str = "Explain the architecture, entry points, and key data flows.",
        model: str | None = None,
    ) -> dict[str, Any]:
        """Explain repository architecture from provided context using NVIDIA NIM."""
        prompt = f"Repository context:\n{summary_context}\n\nQuestion:\n{question}"
        result = await self._chat_with_fallback(
            task_type="reasoning",
            preferred_model=model,
            messages=[
                {"role": "system", "content": "Explain repository architecture clearly based strictly on context."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=1600,
        )
        return {"model": result["model"], "explanation": result["content"], "usage": result["usage"]}

    async def nvidia_health_check(self) -> dict[str, Any]:
        """Check NVIDIA NIM API connectivity, credential availability, and model discovery."""
        return await self.client.health_check()

    async def nvidia_compare_models(
        self,
        prompt: str,
        models: list[str] | None = None,
        max_tokens: int = 512,
    ) -> dict[str, Any]:
        """Compare responses from multiple discovered NVIDIA NIM models on the same prompt."""
        discovered = await self.registry.refresh()
        target_ids = models if models else [m.model_id for m in discovered[:2]]
        if not target_ids:
            return {"error": "No NVIDIA models available for comparison.", "results": []}

        async def _run_one(mid: str) -> dict[str, Any]:
            try:
                res = await self.client.chat_completion(
                    model=mid,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                    max_tokens=max_tokens,
                )
                return {"model": res["model"], "status": "ok", "content": res["content"], "usage": res["usage"]}
            except Exception as exc:
                return {"model": mid, "status": "error", "error": redact_secret(str(exc))}

        results = await asyncio.gather(*[_run_one(mid) for mid in target_ids])
        return {"prompt": prompt[:160], "compared_count": len(results), "results": list(results)}


def register_nvidia_tools(mcp: MCPServer, toolbox: NvidiaMCPToolbox | None = None) -> NvidiaMCPToolbox:
    """Register all 8 NVIDIA NIM tools onto an MCPServer instance."""
    tb = toolbox or NvidiaMCPToolbox()
    mcp.tool(description="List dynamically discovered NVIDIA NIM models (/models).")(tb.nvidia_list_models)
    mcp.tool(description="Run chat completion on an NVIDIA NIM model via NEURON MCP.")(tb.nvidia_chat)
    mcp.tool(description="Perform code review using an NVIDIA NIM coding model.")(tb.nvidia_code_review)
    mcp.tool(description="Generate a code proposal via NVIDIA NIM (requires user approval before writing).")(
        tb.nvidia_generate_code
    )
    mcp.tool(description="Debug code and an error trace using NVIDIA NIM.")(tb.nvidia_debug_code)
    mcp.tool(description="Explain repository architecture from context using NVIDIA NIM.")(
        tb.nvidia_explain_repository
    )
    mcp.tool(description="Check NVIDIA NIM API connectivity and model discovery health.")(tb.nvidia_health_check)
    mcp.tool(description="Compare responses from multiple NVIDIA NIM models on the same prompt.")(
        tb.nvidia_compare_models
    )
    return tb


def create_nvidia_mcp_server(toolbox: NvidiaMCPToolbox | None = None) -> MCPServer:
    """Create the standalone NVIDIA NIM STDIO MCPServer for Google Antigravity."""
    mcp = MCPServer(
        name="NVIDIA-NIM",
        title="NEURON NVIDIA NIM Gateway",
        version="1.0.0",
        description=(
            "Direct NVIDIA NIM inference tools exposed by NEURON. "
            "Explicit MCP tool gateway; does not replace Antigravity's built-in LLM."
        ),
        instructions="Use nvidia_list_models or nvidia_health_check before calling nvidia_chat if model IDs are unknown.",
        log_level="WARNING",
    )
    register_nvidia_tools(mcp, toolbox)
    return mcp


def main() -> None:
    configure_mcp_stderr_logging("INFO")
    server = create_nvidia_mcp_server()
    try:
        server.run(transport="stdio")
    except KeyboardInterrupt:
        print("NVIDIA NIM MCP server shutting down cleanly.", file=sys.stderr)


if __name__ == "__main__":
    main()
