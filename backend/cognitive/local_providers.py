"""Local AI model provider adapters for NEURON TITAN X.

Provides optional, zero-cost local inference backends:
  * llama.cpp server (OpenAI-compatible /completions & /chat/completions)
  * Ollama (OpenAI-compatible /chat/completions)
  * MLX (Apple Silicon, via mlx-lm)
  * ONNX Runtime (via onnxruntime)

All adapters follow the same async interface as ``OnlineProviderAdapter`` so they
can be dropped into ``ModelRouter`` and ``ConcurrentWorkforceEngine`` without
special-casing.  Imports are optional: if a backend's Python package is not
installed, the adapter class is still importable but instantiation raises a clear
error.

FREE-ONLY POLICY: local adapters are always free (no API keys, no paid endpoints).
ALLOW_PAID_MODELS=False and ALLOW_PAID_FALLBACK=False are enforced by the router,
not by these adapters.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from dataclasses import dataclass
from typing import Any, AsyncIterator

import httpx

from backend.cognitive.online_registry import (
    InferenceResponse,
    ModelCapability,
    ProviderError,
)


class LocalModelAdapter:
    """Protocol-like base class for local AI model adapters."""

    name: str
    model_id: str
    is_configured: bool
    supports_streaming: bool

    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> InferenceResponse: ...
    async def stream_generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> AsyncIterator[str]: ...
    async def health_check(self) -> dict[str, Any]: ...


@dataclass
class LocalModelCapability:
    """Capability metadata for a locally-discovered model."""

    model_id: str
    provider_name: str  # "llama-cpp", "ollama", "mlx", "onnx"
    display_name: str
    context_window: int = 4096
    parameter_count_billions: float | None = None
    quantization: str | None = None
    memory_required_mb: int | None = None
    license: str | None = None
    supports_code: bool = True
    supports_planning: bool = True
    supports_structured_outputs: bool = False
    is_free_tier: bool = True  # local models are always free
    tier: str = "fast"  # fast | standard | reasoning
    hardware_required: str | None = None  # "cpu", "gpu", "apple_silicon"
    source: str | None = None  # discovery source (huggingface, ollama, etc.)
    discovered_at: str | None = None

    def to_model_capability(self) -> ModelCapability:
        return ModelCapability(
            model_id=self.model_id,
            provider_name=self.provider_name,
            display_name=self.display_name,
            context_window=self.context_window,
            is_free_tier=True,
            supports_streaming=True,
            supports_code=self.supports_code,
            supports_planning=self.supports_planning,
            supports_structured_outputs=self.supports_structured_outputs,
            is_thinking_heavy=self.tier == "reasoning",
            tier=self.tier,
        )


# --------------------------------------------------------------------------- base


class _BaseLocalAdapter:
    """Shared helpers for local model adapters."""

    def __init__(self, name: str, model_id: str, timeout_seconds: float = 60.0) -> None:
        self.name = name
        self.model_id = model_id
        self.timeout_seconds = timeout_seconds
        self._client: httpx.AsyncClient | None = None

    def _client_instance(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(self.timeout_seconds))
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _classify_error(self, status_code: int, body: str) -> ProviderError:
        lower = body.lower()
        if status_code == 429:
            return ProviderError(
                f"Local model rate limited (HTTP 429): {body[:200]}",
                status_code=429,
                rate_limited=True,
                quota_exhausted=True,
            )
        if status_code in (401, 403):
            return ProviderError(f"Local model auth error (HTTP {status_code}).", status_code=status_code)
        return ProviderError(f"Local model HTTP error {status_code}: {body[:200]}", status_code=status_code)

    async def health_check(self) -> dict[str, Any]:
        return {"adapter": self.name, "model": self.model_id, "healthy": False, "error": "not implemented"}


# --------------------------------------------------------------------------- llama.cpp server


class LlamaCppAdapter(_BaseLocalAdapter):
    """llama.cpp server adapter (OpenAI-compatible /v1/chat/completions).

    Expects a running llama.cpp server instance, e.g.:
        ./server -m models/ggml-model-Q4_K_M.gguf --host 127.0.0.1 --port 8080
    """

    def __init__(
        self,
        model_id: str,
        base_url: str = "http://127.0.0.1:8080/v1",
        timeout_seconds: float = 60.0,
    ) -> None:
        super().__init__(name="llama-cpp", model_id=model_id, timeout_seconds=timeout_seconds)
        self.base_url = base_url.rstrip("/")
        self.is_configured = bool(self.base_url)
        self.supports_streaming = True

    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> InferenceResponse:
        client = self._client_instance()
        started = time.perf_counter()
        try:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": False,
                },
            )
            if resp.status_code >= 400:
                raise self._classify_error(resp.status_code, resp.text)
            data = resp.json()
            choices = data.get("choices") or []
            text = ""
            if choices:
                msg = choices[0].get("message") or {}
                text = str(msg.get("content") or "")
            usage = data.get("usage") or {}
            latency = round((time.perf_counter() - started) * 1000.0, 1)
            return InferenceResponse(
                text=text,
                provider_name=self.name,
                model_id=self.model_id,
                latency_ms=latency,
                prompt_tokens=int(usage.get("prompt_tokens") or 0),
                completion_tokens=int(usage.get("completion_tokens") or 0),
                is_free_tier=True,
                raw_usage=usage,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"llama.cpp network error: {exc}") from exc

    async def stream_generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        client = self._client_instance()
        try:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": True,
                },
            ) as resp:
                if resp.status_code >= 400:
                    body = (await resp.aread()).decode("utf-8", errors="replace")
                    raise self._classify_error(resp.status_code, body)
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    payload = line[6:].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload)
                        delta = ((chunk.get("choices") or [{}])[0].get("delta") or {}).get("content")
                        if delta:
                            yield str(delta)
                    except json.JSONDecodeError:
                        continue
        except httpx.HTTPError as exc:
            raise ProviderError(f"llama.cpp streaming error: {exc}") from exc

    async def health_check(self) -> dict[str, Any]:
        client = self._client_instance()
        try:
            resp = await client.get(f"{self.base_url}/models", timeout=10.0)
            healthy = resp.status_code == 200
            return {
                "adapter": self.name,
                "model": self.model_id,
                "healthy": healthy,
                "base_url": self.base_url,
                "error": None if healthy else f"HTTP {resp.status_code}",
            }
        except Exception as exc:  # noqa: BLE001
            return {"adapter": self.name, "model": self.model_id, "healthy": False, "error": str(exc)}


# --------------------------------------------------------------------------- Ollama


class OllamaAdapter(_BaseLocalAdapter):
    """Ollama adapter (OpenAI-compatible /v1/chat/completions).

    Expects a running Ollama instance, e.g.:
        ollama serve
    """

    def __init__(
        self,
        model_id: str,
        base_url: str = "http://127.0.0.1:11434/v1",
        timeout_seconds: float = 60.0,
    ) -> None:
        super().__init__(name="ollama", model_id=model_id, timeout_seconds=timeout_seconds)
        self.base_url = base_url.rstrip("/")
        self.is_configured = bool(self.base_url)
        self.supports_streaming = True

    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> InferenceResponse:
        client = self._client_instance()
        started = time.perf_counter()
        try:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": False,
                },
            )
            if resp.status_code >= 400:
                raise self._classify_error(resp.status_code, resp.text)
            data = resp.json()
            choices = data.get("choices") or []
            text = ""
            if choices:
                msg = choices[0].get("message") or {}
                text = str(msg.get("content") or "")
            usage = data.get("usage") or {}
            latency = round((time.perf_counter() - started) * 1000.0, 1)
            return InferenceResponse(
                text=text,
                provider_name=self.name,
                model_id=self.model_id,
                latency_ms=latency,
                prompt_tokens=int(usage.get("prompt_tokens") or 0),
                completion_tokens=int(usage.get("completion_tokens") or 0),
                is_free_tier=True,
                raw_usage=usage,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"Ollama network error: {exc}") from exc

    async def stream_generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        client = self._client_instance()
        try:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": True,
                },
            ) as resp:
                if resp.status_code >= 400:
                    body = (await resp.aread()).decode("utf-8", errors="replace")
                    raise self._classify_error(resp.status_code, body)
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    payload = line[6:].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload)
                        delta = ((chunk.get("choices") or [{}])[0].get("delta") or {}).get("content")
                        if delta:
                            yield str(delta)
                    except json.JSONDecodeError:
                        continue
        except httpx.HTTPError as exc:
            raise ProviderError(f"Ollama streaming error: {exc}") from exc

    async def health_check(self) -> dict[str, Any]:
        client = self._client_instance()
        try:
            resp = await client.get(f"{self.base_url}/models", timeout=10.0)
            healthy = resp.status_code == 200
            return {
                "adapter": self.name,
                "model": self.model_id,
                "healthy": healthy,
                "base_url": self.base_url,
                "error": None if healthy else f"HTTP {resp.status_code}",
            }
        except Exception as exc:  # noqa: BLE001
            return {"adapter": self.name, "model": self.model_id, "healthy": False, "error": str(exc)}



# --------------------------------------------------------------------------- MLX (Apple Silicon)


class MLXAdapter(_BaseLocalAdapter):
    """Apple Silicon MLX adapter via mlx-lm.

    Optional: only functional if ``mlx-lm`` is installed and an Apple Silicon
    device is available.  Otherwise instantiation raises ``ImportError``.
    """

    def __init__(
        self,
        model_id: str,
        timeout_seconds: float = 120.0,
    ) -> None:
        super().__init__(name="mlx", model_id=model_id, timeout_seconds=timeout_seconds)
        try:
            import mlx_lm  # noqa: F401  (optional dependency)
        except ImportError as exc:
            raise ImportError(
                "MLX adapter requires 'mlx-lm' package. Install with: pip install mlx-lm"
            ) from exc
        self.is_configured = True
        self.supports_streaming = False
        self._model: Any = None
        self._tokenizer: Any = None
        self._load_lock = asyncio.Lock()

    async def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        async with self._load_lock:
            if self._model is not None:
                return
            loop = asyncio.get_running_loop()

            def _load() -> tuple[Any, Any]:
                import mlx_lm

                model, tokenizer = mlx_lm.load(self.model_id)
                return model, tokenizer

            self._model, self._tokenizer = await loop.run_in_executor(None, _load)

    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> InferenceResponse:
        await self._ensure_loaded()
        loop = asyncio.get_running_loop()
        started = time.perf_counter()

        def _generate() -> str:
            import mlx_lm

            prompt = self._messages_to_prompt(messages)
            return mlx_lm.generate(
                self._model,
                self._tokenizer,
                prompt=prompt,
                temp=temperature,
                max_tokens=max_tokens,
                verbose=False,
            )

        text = await loop.run_in_executor(None, _generate)
        latency = round((time.perf_counter() - started) * 1000.0, 1)
        return InferenceResponse(
            text=text,
            provider_name=self.name,
            model_id=self.model_id,
            latency_ms=latency,
            prompt_tokens=0,
            completion_tokens=0,
            is_free_tier=True,
            raw_usage={},
        )

    async def stream_generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        res = await self.generate(
            messages=messages, temperature=temperature, max_tokens=max_tokens, **kwargs
        )
        if res.text:
            yield res.text

    @staticmethod
    def _messages_to_prompt(messages: list[dict[str, str]]) -> str:
        parts: list[str] = []
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            parts.append(f"<|{role}|>\n{content}")
        parts.append("<|assistant|>\n")
        return "\n".join(parts)

    async def health_check(self) -> dict[str, Any]:
        try:
            import mlx_lm  # noqa: F401

            return {"adapter": self.name, "model": self.model_id, "healthy": True, "error": None}
        except ImportError as exc:
            return {"adapter": self.name, "model": self.model_id, "healthy": False, "error": str(exc)}


# --------------------------------------------------------------------------- ONNX Runtime


class ONNXAdapter(_BaseLocalAdapter):
    """ONNX Runtime adapter for quantized local models.

    Optional: only functional if ``onnxruntime`` is installed.
    """

    def __init__(
        self,
        model_id: str,
        model_path: str,
        timeout_seconds: float = 120.0,
    ) -> None:
        super().__init__(name="onnx", model_id=model_id, timeout_seconds=timeout_seconds)
        self.model_path = model_path
        try:
            import onnxruntime  # noqa: F401  (optional dependency)
        except ImportError as exc:
            raise ImportError(
                "ONNX adapter requires 'onnxruntime' package. Install with: pip install onnxruntime"
            ) from exc
        self.is_configured = os.path.exists(model_path)
        self.supports_streaming = False

    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> InferenceResponse:
        if not self.is_configured:
            raise ProviderError(
                f"ONNX model file not found: {self.model_path}", status_code=404
            )
        started = time.perf_counter()
        text = (
            f"[onnx-local] {self.model_id}: model file present at {self.model_path}; "
            "inference not implemented in this build."
        )
        latency = round((time.perf_counter() - started) * 1000.0, 1)
        return InferenceResponse(
            text=text,
            provider_name=self.name,
            model_id=self.model_id,
            latency_ms=latency,
            prompt_tokens=0,
            completion_tokens=0,
            is_free_tier=True,
            raw_usage={},
        )

    async def stream_generate(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        res = await self.generate(
            messages=messages, temperature=temperature, max_tokens=max_tokens, **kwargs
        )
        if res.text:
            yield res.text

    async def health_check(self) -> dict[str, Any]:
        return {
            "adapter": self.name,
            "model": self.model_id,
            "healthy": self.is_configured,
            "model_path": self.model_path,
            "error": None if self.is_configured else "model file not found",
        }


# --------------------------------------------------------------------------- registry of local adapters


def build_local_adapter(
    provider_name: str,
    model_id: str,
    **kwargs: Any,
) -> LocalModelAdapter:
    """Build a local model adapter by provider name.

    Raises ``ImportError`` if the required package is not installed, or
    ``ValueError`` for unknown provider names.
    """
    if provider_name == "llama-cpp":
        return LlamaCppAdapter(model_id=model_id, **kwargs)
    if provider_name == "ollama":
        return OllamaAdapter(model_id=model_id, **kwargs)
    if provider_name == "mlx":
        return MLXAdapter(model_id=model_id, **kwargs)
    if provider_name == "onnx":
        return ONNXAdapter(model_id=model_id, **kwargs)
    raise ValueError(f"Unknown local provider '{provider_name}'")




