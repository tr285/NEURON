"""Provider-independent optional AI summarization abstraction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from backend.core.exceptions import SecurityBoundaryError


@dataclass(frozen=True)
class ProviderSummaryResult:
    """Result from a summarization provider; clearly marks verification status."""

    text: str
    provider_name: str
    is_ai_generated: bool
    verified: bool = False  # AI summaries are never auto-marked verified


class LLMProvider(Protocol):
    """Protocol for optional external or local LLM adapters."""

    name: str
    is_external: bool

    def is_configured(self) -> bool:
        ...

    def summarize(self, prompt: str, user_consent: bool = False) -> ProviderSummaryResult:
        ...


class OfflineDeterministicProvider:
    """Default offline, zero-model deterministic summarizer."""

    name = "offline-deterministic"
    is_external = False

    def is_configured(self) -> bool:
        return True

    def summarize(self, prompt: str, user_consent: bool = False) -> ProviderSummaryResult:
        lines = [line.strip() for line in prompt.splitlines() if line.strip()]
        condensed = " | ".join(lines[:8])[:800]
        return ProviderSummaryResult(
            text=condensed,
            provider_name=self.name,
            is_ai_generated=False,
            verified=True,
        )


class ProviderRegistry:
    """Manages configured providers and enforces explicit user consent for external calls."""

    def __init__(self, offline_mode: bool = True) -> None:
        self.offline_mode = offline_mode
        self._providers: dict[str, LLMProvider] = {
            "offline-deterministic": OfflineDeterministicProvider()
        }
        self._active_name = "offline-deterministic"

    def register(self, provider: LLMProvider) -> None:
        self._providers[provider.name] = provider

    def set_active(self, name: str) -> None:
        if name not in self._providers:
            raise ValueError(f"Unknown provider '{name}'")
        self._active_name = name

    def get_active(self) -> LLMProvider:
        return self._providers[self._active_name]

    def summarize(
        self,
        prompt: str,
        provider_name: str | None = None,
        user_consent: bool = False,
    ) -> ProviderSummaryResult:
        provider = self._providers.get(provider_name or self._active_name)
        if not provider:
            raise ValueError(f"Provider '{provider_name}' is not registered.")
        if provider.is_external:
            if self.offline_mode:
                raise SecurityBoundaryError(
                    "External AI provider blocked while NEURON is in offline-first mode."
                )
            if not user_consent:
                raise SecurityBoundaryError(
                    "Explicit user consent is required before transmitting context to an external provider."
                )
        return provider.summarize(prompt, user_consent=user_consent)
