"""Centralized NVIDIA NIM Model Registry and NEURON OnlineModelRegistry bridge."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from backend.cognitive.online_registry import ModelCapability, OnlineModelRegistry
from backend.integrations.nvidia.client import NvidiaNIMClient, NvidiaValidationError


@dataclass(slots=True)
class NvidiaModelMetadata:
    model_id: str
    owned_by: str
    is_coding: bool
    is_reasoning: bool
    context_window: int | None
    available: bool = True
    is_free_tier: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _classify_model(raw: dict[str, Any]) -> NvidiaModelMetadata:
    mid = str(raw.get("id", "")).strip()
    lower = mid.lower()
    owned_by = str(raw.get("owned_by") or "nvidia")
    is_non_chat = any(
        k in lower for k in ("embed", "rerank", "gliner", "pii", "clip", "whisper", "parse", "ocr", "translate", "riva")
    )
    is_chat = (not is_non_chat) and any(
        k in lower for k in ("instruct", "-it", "chat", "llama", "qwen", "gemma", "mistral", "deepseek", "nemotron")
    )
    is_coding = (not is_non_chat) and any(
        k in lower for k in ("coder", "code", "codellama", "deepseek", "qwen", "starcoder")
    )
    is_reasoning = (not is_non_chat) and any(
        k in lower for k in ("r1", "reason", "70b", "405b", "nemotron", "llama-3.3", "qwen", "gemma-3-12b")
    )
    ctx_raw = raw.get("context_length") or raw.get("max_context_length") or raw.get("context_window")
    ctx = int(ctx_raw) if isinstance(ctx_raw, (int, float)) and ctx_raw > 0 else None
    return NvidiaModelMetadata(
        model_id=mid,
        owned_by=owned_by,
        is_coding=is_coding,
        is_reasoning=is_reasoning,
        context_window=ctx,
        available=is_chat or is_coding or is_reasoning,
        is_free_tier=True,
    )


class NvidiaModelRegistry:
    """Discovers, classifies, caches, and selects NVIDIA NIM models dynamically."""

    def __init__(
        self,
        client: NvidiaNIMClient | None = None,
        online_registry: OnlineModelRegistry | None = None,
    ) -> None:
        self.client = client or NvidiaNIMClient()
        self.online_registry = online_registry
        self._models: dict[str, NvidiaModelMetadata] = {}

    async def refresh(self, *, api_key: str | None = None) -> list[NvidiaModelMetadata]:
        raw_models = await self.client.list_models(api_key=api_key)
        classified = [_classify_model(item) for item in raw_models if item.get("id")]
        self._models = {m.model_id: m for m in classified}

        if self.online_registry is not None and classified:
            caps = [
                ModelCapability(
                    model_id=m.model_id,
                    provider_name="nvidia",
                    display_name=m.model_id,
                    context_window=m.context_window or 32768,
                    is_free_tier=m.is_free_tier,
                    supports_code=m.is_coding,
                    supports_planning=m.is_reasoning,
                    tier="reasoning" if m.is_reasoning else "fast",
                )
                for m in classified
            ]
            self.online_registry.register_provider(
                name="nvidia",
                provider_type="openai_compatible",
                base_url=self.client.base_url,
                enabled=True,
                allow_paid=False,
                models=caps,
                config={"env_key": "NVIDIA_API_KEY"},
            )
        return classified

    def list_cached(
        self,
        *,
        coding_only: bool = False,
        reasoning_only: bool = False,
    ) -> list[NvidiaModelMetadata]:
        items = list(self._models.values())
        if coding_only:
            items = [m for m in items if m.is_coding]
        if reasoning_only:
            items = [m for m in items if m.is_reasoning]
        return items

    async def select_model(
        self,
        *,
        task_type: str = "general",
        preferred_model: str | None = None,
        api_key: str | None = None,
    ) -> NvidiaModelMetadata:
        """Select an available NVIDIA model with dynamic fallback."""
        if not self._models:
            await self.refresh(api_key=api_key)

        if preferred_model:
            valid = self.client.validate_model_id(preferred_model)
            if valid in self._models and self._models[valid].available:
                return self._models[valid]

        candidates = [m for m in self._models.values() if m.available]
        if not candidates:
            raise NvidiaValidationError("No available NVIDIA NIM models discovered.")

        if task_type == "coding":
            coding = [m for m in candidates if m.is_coding and ("instruct" in m.model_id.lower() or "chat" in m.model_id.lower() or "coder" in m.model_id.lower())]
            if coding:
                return coding[0]
            any_coding = [m for m in candidates if m.is_coding]
            if any_coding:
                return any_coding[0]
        elif task_type == "reasoning":
            reasoning = [m for m in candidates if m.is_reasoning]
            if reasoning:
                return reasoning[0]

        chat_pref = [m for m in candidates if any(k in m.model_id.lower() for k in ("instruct", "-it", "chat", "flash"))]
        if chat_pref:
            return chat_pref[0]
        return candidates[0]

    def mark_unavailable(self, model_id: str) -> None:
        if model_id in self._models:
            self._models[model_id].available = False
