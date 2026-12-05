"""Async HTTP client for NVIDIA NIM API (https://integrate.api.nvidia.com/v1)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from typing import Any, AsyncIterator

import httpx

from backend.security.keychain import MacOSKeychainStore

NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
_MODEL_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{1,127}$")
logger = logging.getLogger("neuron.nvidia.client")


def redact_secret(text: str, secret: str | None = None) -> str:
    """Redact API keys and bearer tokens from logs and error strings."""
    cleaned = text
    if secret and len(secret) >= 6:
        cleaned = cleaned.replace(secret, "[REDACTED]")
    cleaned = re.sub(r"nvapi-[A-Za-z0-9_-]{8,}", "nvapi-[REDACTED]", cleaned)
    cleaned = re.sub(r"Bearer\s+[A-Za-z0-9._-]{8,}", "Bearer [REDACTED]", cleaned, flags=re.IGNORECASE)
    return cleaned


class NvidiaError(RuntimeError):
    """Base error for NVIDIA NIM client failures."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(redact_secret(message))
        self.status_code = status_code


class NvidiaAuthError(NvidiaError):
    """Raised on missing or invalid NVIDIA API credentials (401/403)."""


class NvidiaRateLimitError(NvidiaError):
    """Raised when NVIDIA NIM returns HTTP 429."""


class NvidiaNetworkError(NvidiaError):
    """Raised on network/timeout failures."""


class NvidiaValidationError(NvidiaError):
    """Raised on invalid model IDs or request payloads."""


class NvidiaNIMClient:
    """Direct NVIDIA NIM OpenAI-compatible client with Keychain auth, retries, and streaming."""

    def __init__(
        self,
        *,
        base_url: str = NVIDIA_BASE_URL,
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
        keychain: MacOSKeychainStore | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, max_retries)
        self.keychain = keychain or MacOSKeychainStore()
        self._external_client = http_client

    def resolve_api_key(self, explicit_key: str | None = None) -> str:
        """Resolve NVIDIA API key from explicit arg, macOS Keychain, or NVIDIA_API_KEY env."""
        candidates = [
            explicit_key,
            self.keychain.get_secret("nvidia", "api_key"),
            os.getenv("NVIDIA_API_KEY"),
        ]
        for raw in candidates:
            if raw and raw.strip():
                return raw.strip()
        raise NvidiaAuthError(
            "NVIDIA API key is not configured. Store it in macOS Keychain (provider='nvidia') "
            "or set NVIDIA_API_KEY."
        )

    def store_api_key(self, api_key: str) -> None:
        cleaned = (api_key or "").strip()
        if len(cleaned) < 8:
            raise NvidiaValidationError("NVIDIA API key is invalid or too short.")
        self.keychain.set_secret("nvidia", "api_key", cleaned)

    @staticmethod
    def validate_model_id(model_id: str) -> str:
        cleaned = (model_id or "").strip()
        if not _MODEL_ID_PATTERN.match(cleaned):
            raise NvidiaValidationError(f"Invalid NVIDIA model ID format: '{cleaned[:64]}'")
        return cleaned

    def _build_client(self) -> httpx.AsyncClient:
        if self._external_client is not None:
            return self._external_client
        return httpx.AsyncClient(timeout=httpx.Timeout(self.timeout_seconds))

    @staticmethod
    def _classify_response_error(status_code: int, body: str, api_key: str) -> NvidiaError:
        safe_body = redact_secret(body[:300], api_key)
        if status_code in (401, 403):
            return NvidiaAuthError(
                f"NVIDIA authentication failed (HTTP {status_code}).",
                status_code=status_code,
            )
        if status_code == 429:
            return NvidiaRateLimitError(
                f"NVIDIA rate limit exceeded (HTTP 429): {safe_body}",
                status_code=429,
            )
        return NvidiaError(
            f"NVIDIA API error (HTTP {status_code}): {safe_body}",
            status_code=status_code,
        )

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        api_key: str | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        key = self.resolve_api_key(api_key)
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        url = f"{self.base_url}{path}"
        client = self._build_client()
        close_client = self._external_client is None
        try:
            last_exc: Exception | None = None
            for attempt in range(self.max_retries + 1):
                try:
                    resp = await client.request(method, url, headers=headers, json=json_body)
                    if resp.status_code == 429 or resp.status_code >= 500:
                        err = self._classify_response_error(resp.status_code, resp.text, key)
                        if attempt < self.max_retries:
                            await asyncio.sleep(0.25 * (2**attempt))
                            last_exc = err
                            continue
                        raise err
                    if resp.status_code >= 400:
                        raise self._classify_response_error(resp.status_code, resp.text, key)
                    return dict(resp.json())
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_exc = NvidiaNetworkError(f"NVIDIA network error: {redact_secret(str(exc), key)}")
                    if attempt < self.max_retries:
                        await asyncio.sleep(0.25 * (2**attempt))
                        continue
                    raise last_exc from exc
            raise last_exc or NvidiaNetworkError("NVIDIA request failed after retries.")
        finally:
            if close_client:
                await client.aclose()

    async def list_models(self, *, api_key: str | None = None) -> list[dict[str, Any]]:
        """Dynamically discover models via GET /models."""
        data = await self._request_json("GET", "/models", api_key=api_key)
        items = data.get("data", [])
        return [dict(item) for item in items if isinstance(item, dict) and item.get("id")]

    async def is_model_available(self, model_id: str, *, api_key: str | None = None) -> bool:
        target = self.validate_model_id(model_id)
        models = await self.list_models(api_key=api_key)
        return any(str(m.get("id")) == target for m in models)

    async def health_check(self, *, api_key: str | None = None) -> dict[str, Any]:
        """Verify NVIDIA NIM connectivity and dynamic model discovery."""
        try:
            models = await self.list_models(api_key=api_key)
            return {
                "status": "healthy",
                "base_url": self.base_url,
                "models_discovered": len(models),
                "sample_models": [str(m.get("id")) for m in models[:5]],
            }
        except NvidiaAuthError as exc:
            return {"status": "auth_error", "base_url": self.base_url, "error": str(exc)}
        except NvidiaRateLimitError as exc:
            return {"status": "rate_limited", "base_url": self.base_url, "error": str(exc)}
        except NvidiaError as exc:
            return {"status": "unreachable", "base_url": self.base_url, "error": str(exc)}

    async def chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        api_key: str | None = None,
    ) -> dict[str, Any]:
        """Run non-streaming chat completion via POST /chat/completions."""
        valid_model = self.validate_model_id(model)
        payload = {
            "model": valid_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        data = await self._request_json("POST", "/chat/completions", api_key=api_key, json_body=payload)
        choices = data.get("choices", [])
        content = ""
        if choices and isinstance(choices[0], dict):
            msg = choices[0].get("message") or {}
            content = str(msg.get("content") or "")
        return {
            "model": str(data.get("model") or valid_model),
            "content": content,
            "usage": data.get("usage") or {},
            "raw": data,
        }

    async def stream_chat_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        api_key: str | None = None,
    ) -> AsyncIterator[str]:
        """Stream text deltas from POST /chat/completions with stream=True."""
        valid_model = self.validate_model_id(model)
        key = self.resolve_api_key(api_key)
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }
        payload = {
            "model": valid_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        url = f"{self.base_url}/chat/completions"
        client = self._build_client()
        close_client = self._external_client is None
        try:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code >= 400:
                    body = (await resp.aread()).decode("utf-8", errors="replace")
                    raise self._classify_response_error(resp.status_code, body, key)
                async for line in resp.aiter_lines():
                    raw = line.strip()
                    if not raw or not raw.startswith("data:"):
                        continue
                    chunk = raw[5:].strip()
                    if chunk == "[DONE]":
                        break
                    try:
                        obj = json.loads(chunk)
                    except json.JSONDecodeError:
                        continue
                    choices = obj.get("choices") or []
                    if choices and isinstance(choices[0], dict):
                        delta = (choices[0].get("delta") or {}).get("content")
                        if delta:
                            yield str(delta)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise NvidiaNetworkError(f"NVIDIA stream network error: {redact_secret(str(exc), key)}") from exc
        finally:
            if close_client:
                await client.aclose()
