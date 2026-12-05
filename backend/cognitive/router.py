"""Intelligent Model Router for cloud-powered autonomous coding."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, AsyncIterator, Literal

from backend.cognitive.online_registry import (
    InferenceResponse,
    ModelCapability,
    OnlineModelRegistry,
    ProviderError,
)
from backend.cognitive.selection import estimate_tokens

TaskComplexity = Literal["simple", "complex"]


@dataclass(frozen=True)
class RoutingDecision:
    """Selected model and fallback chain for a task."""

    complexity: TaskComplexity
    candidates: list[ModelCapability]
    reason: str


class ModelUnavailableError(RuntimeError):
    """Raised when no free/available online model can serve the request."""


class ModelRouter:
    """Selects free, healthy online models by task complexity with automatic fallback."""

    def __init__(self, registry: OnlineModelRegistry, offline_mode: bool | None = False) -> None:
        self.registry = registry
        self._offline_mode_override = offline_mode

    def is_offline_mode(self) -> bool:
        """Check whether offline-first mode is active (override or persisted application_settings)."""
        if self._offline_mode_override is not None:
            return self._offline_mode_override
        try:
            with self.registry.db_manager.connection() as conn:
                row = conn.execute(
                    "SELECT value FROM application_settings WHERE key = 'offline_mode';"
                ).fetchone()
                if row is not None:
                    return str(row["value"]).strip().lower() in ("true", "1", "yes")
        except Exception:
            pass
        return False

    def classify_complexity(self, prompt: str, explicit: TaskComplexity | None = None) -> TaskComplexity:
        if explicit in ("simple", "complex"):
            return explicit
        lower = prompt.lower()
        complex_signals = (
            "implement",
            "refactor",
            "multi-file",
            "architecture",
            "debug",
            "fix",
            "migration",
            "endpoint",
            "test",
            "patch",
        )
        if len(prompt) > 400 or any(tok in lower for tok in complex_signals):
            return "complex"
        return "simple"

    def select_candidates(
        self,
        *,
        prompt: str,
        messages: list[dict[str, str]] | None = None,
        complexity: TaskComplexity | None = None,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        allow_paid: bool = False,
        require_structured: bool = False,
    ) -> RoutingDecision:
        resolved_complexity = self.classify_complexity(prompt, explicit=complexity)
        if self.is_offline_mode():
            return RoutingDecision(
                complexity=resolved_complexity,
                candidates=[],
                reason="Offline mode is enabled (offline_mode=True). Enable online inference opt-in to use free cloud models.",
            )
        required_tokens = estimate_tokens(prompt)
        if messages:
            required_tokens = sum(estimate_tokens(m.get("content", "")) for m in messages)

        available = self.registry.list_available_models(include_paid=allow_paid)
        # Never silently route to a paid model
        eligible = [
            m
            for m in available
            if (m.is_free_tier or allow_paid) and m.context_window >= max(1024, required_tokens + 512)
        ]

        if preferred_provider:
            prov_filtered = [m for m in eligible if m.provider_name == preferred_provider]
            if prov_filtered:
                eligible = prov_filtered
        if preferred_model:
            exact = [m for m in eligible if m.model_id == preferred_model]
            if not exact and not allow_paid:
                return RoutingDecision(
                    complexity=resolved_complexity,
                    candidates=[],
                    reason=(
                        f"Requested model '{preferred_model}' is not an available free-tier model "
                        "and spending policy (allow_paid=False) forbids paid models."
                    ),
                )
            others = [m for m in eligible if m.model_id != preferred_model]
            eligible = exact + others

        # Filter to code-capable text models when available
        code_capable = [m for m in eligible if m.supports_code]
        if code_capable:
            eligible = code_capable

        if resolved_complexity == "complex":
            # Inspect capabilities before assigning complex coding tasks
            capable = [m for m in eligible if m.supports_code and m.supports_planning]
            if capable:
                eligible = capable

        if not eligible:
            return RoutingDecision(
                complexity=resolved_complexity,
                candidates=[],
                reason="No free, configured, and healthy online inference provider is currently available.",
            )

        providers_by_name = {p["name"]: p for p in self.registry.list_providers()}

        def _score(model: ModelCapability) -> tuple[int, int, int, int, int, float, int]:
            # 0. Explicit user-selected model always comes first
            pref_rank = 0 if (preferred_model and model.model_id == preferred_model) else 1
            # 1. Free tier always strictly preferred
            free_rank = 0 if model.is_free_tier else 1
            # 2. Avoid slow thinking-heavy models when structured JSON is required
            thinking_rank = 1 if (require_structured and model.is_thinking_heavy) else 0
            # 3. Prefer structured output support when requested
            struct_rank = 0 if (require_structured and model.supports_structured_outputs) else 1
            # 4. Tier match for complexity
            if resolved_complexity == "complex":
                tier_rank = 0 if model.tier == "reasoning" else (1 if model.tier == "fast" else 2)
            else:
                tier_rank = 0 if model.tier == "fast" else (1 if model.tier == "standard" else 2)
            # 5. Lower latency preferred
            latency = float((providers_by_name.get(model.provider_name) or {}).get("avg_latency_ms") or 0.0)
            # 6. Larger context window as tiebreaker
            return (pref_rank, free_rank, thinking_rank, struct_rank, tier_rank, latency, -model.context_window)

        ranked = sorted(eligible, key=_score)
        return RoutingDecision(
            complexity=resolved_complexity,
            candidates=ranked,
            reason=f"Selected {len(ranked)} candidate(s) for {resolved_complexity} task.",
        )

    async def route_and_generate(
        self,
        *,
        messages: list[dict[str, str]],
        complexity: TaskComplexity | None = None,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        allow_paid: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        response_format: dict[str, Any] | None = None,
    ) -> InferenceResponse:
        prompt_text = "\n".join(m.get("content", "") for m in messages)
        decision = self.select_candidates(
            prompt=prompt_text,
            messages=messages,
            complexity=complexity,
            preferred_provider=preferred_provider,
            preferred_model=preferred_model,
            allow_paid=allow_paid,
            require_structured=response_format is not None,
        )
        if not decision.candidates:
            raise ModelUnavailableError(
                "Online inference is temporarily unavailable: no free, enabled, and healthy provider is configured."
            )

        errors: list[str] = []
        for candidate in decision.candidates:
            api_key = self.registry.get_api_key(candidate.provider_name)
            if not api_key:
                continue
            prov = self.registry.get_provider(candidate.provider_name)
            adapter = self.registry.get_adapter(candidate.provider_name)
            try:
                response = await adapter.generate(
                    api_key=api_key,
                    model=candidate,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    extra_config=prov.get("config"),
                    response_format=response_format,
                )
                self.registry.record_success(candidate.provider_name, response.latency_ms)
                return response
            except ProviderError as exc:
                self.registry.record_failure(candidate.provider_name, exc)
                errors.append(f"{candidate.provider_name}/{candidate.model_id}: {exc}")
                continue

        raise ModelUnavailableError(
            "Online inference is temporarily unavailable after fallback attempts: "
            + "; ".join(errors[:4])
        )

    async def route_and_stream(
        self,
        *,
        messages: list[dict[str, str]],
        complexity: TaskComplexity | None = None,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        allow_paid: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> AsyncIterator[str]:
        prompt_text = "\n".join(m.get("content", "") for m in messages)
        decision = self.select_candidates(
            prompt=prompt_text,
            messages=messages,
            complexity=complexity,
            preferred_provider=preferred_provider,
            preferred_model=preferred_model,
            allow_paid=allow_paid,
        )
        if not decision.candidates:
            raise ModelUnavailableError(
                "Online inference is temporarily unavailable: no free, enabled, and healthy provider is configured."
            )

        errors: list[str] = []
        for candidate in decision.candidates:
            api_key = self.registry.get_api_key(candidate.provider_name)
            if not api_key:
                continue
            prov = self.registry.get_provider(candidate.provider_name)
            adapter = self.registry.get_adapter(candidate.provider_name)
            try:
                async for chunk in adapter.stream_generate(
                    api_key=api_key,
                    model=candidate,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    extra_config=prov.get("config"),
                ):
                    yield chunk
                self.registry.record_success(candidate.provider_name, 0.0)
                return
            except ProviderError as exc:
                self.registry.record_failure(candidate.provider_name, exc)
                errors.append(f"{candidate.provider_name}/{candidate.model_id}: {exc}")
                continue

        raise ModelUnavailableError(
            "Streaming inference unavailable after fallback attempts: " + "; ".join(errors[:4])
        )
