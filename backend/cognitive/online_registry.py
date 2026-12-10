"""Online AI Model Registry with provider adapters, discovery, health, and quota tracking."""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, AsyncIterator

import httpx

from backend.security.keychain import MacOSKeychainStore
from database.connection import DatabaseManager


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _utcnow_iso() -> str:
    return _utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")


@dataclass
class ModelCapability:
    """Capability and pricing metadata for an online model."""

    model_id: str
    provider_name: str
    display_name: str
    context_window: int = 32768
    is_free_tier: bool = False
    supports_streaming: bool = True
    supports_code: bool = True
    supports_planning: bool = True
    supports_structured_outputs: bool = False
    is_thinking_heavy: bool = False
    tier: str = "standard"  # fast | standard | reasoning | non_code

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ModelCapability":
        return cls(**data)


@dataclass
class InferenceResponse:
    """Normalized response from an online AI provider."""

    text: str
    provider_name: str
    model_id: str
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    is_free_tier: bool = True
    raw_usage: dict[str, Any] = field(default_factory=dict)


class ProviderError(RuntimeError):
    """Base error for online provider calls."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        rate_limited: bool = False,
        quota_exhausted: bool = False,
        context_exceeded: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.rate_limited = rate_limited
        self.quota_exhausted = quota_exhausted
        self.context_exceeded = context_exceeded


DEFAULT_PROVIDER_CONFIGS: tuple[dict[str, Any], ...] = (
    {
        "id": "prov-gemini",
        "name": "gemini",
        "provider_type": "gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "env_key": "GEMINI_API_KEY",
        "disclosure": "Requests are sent to Google Gemini API using your configured API key.",
        "models": [
            ModelCapability(
                model_id="gemini-2.5-flash",
                provider_name="gemini",
                display_name="Gemini 2.5 Flash",
                context_window=1048576,
                is_free_tier=True,
                tier="fast",
            ),
            ModelCapability(
                model_id="gemini-2.5-pro",
                provider_name="gemini",
                display_name="Gemini 2.5 Pro",
                context_window=1048576,
                is_free_tier=True,
                tier="reasoning",
            ),
        ],
    },
    {
        "id": "prov-groq",
        "name": "groq",
        "provider_type": "openai_compatible",
        "base_url": "https://api.groq.com/openai/v1",
        "env_key": "GROQ_API_KEY",
        "disclosure": "Requests are sent to Groq Cloud API using your configured API key.",
        "models": [
            ModelCapability(
                model_id="llama-3.3-70b-versatile",
                provider_name="groq",
                display_name="Llama 3.3 70B Versatile",
                context_window=131072,
                is_free_tier=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="llama-3.1-8b-instant",
                provider_name="groq",
                display_name="Llama 3.1 8B Instant",
                context_window=131072,
                is_free_tier=True,
                tier="fast",
            ),
        ],
    },
    {
        "id": "prov-openrouter",
        "name": "openrouter",
        "provider_type": "openrouter",
        "base_url": "https://openrouter.ai/api/v1",
        "env_key": "OPENROUTER_API_KEY",
        "disclosure": "Requests are sent to OpenRouter API; only zero-cost (:free) models are used by default.",
        "models": [
            ModelCapability(
                model_id="qwen/qwen-2.5-coder-32b-instruct:free",
                provider_name="openrouter",
                display_name="Qwen 2.5 Coder 32B (Free)",
                context_window=32768,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="meta-llama/llama-3.3-70b-instruct:free",
                provider_name="openrouter",
                display_name="Llama 3.3 70B (Free)",
                context_window=65536,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                tier="standard",
            ),
            ModelCapability(
                model_id="openrouter/free",
                provider_name="openrouter",
                display_name="OpenRouter Free Auto-Router",
                context_window=32768,
                is_free_tier=True,
                supports_code=True,
                supports_planning=False,
                tier="standard",
            ),
            # --- NEURON TITAN X workforce models (verified free on OpenRouter catalog) ---
            ModelCapability(
                model_id="nvidia/nemotron-3-ultra-550b-a55b:free",
                provider_name="openrouter",
                display_name="NVIDIA Nemotron 3 Ultra 550B (Free)",
                context_window=1000000,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                is_thinking_heavy=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="recursive/flint-v1.1:free",
                provider_name="openrouter",
                display_name="Recursive Flint 1.1 (Free)",
                context_window=262144,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                is_thinking_heavy=False,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="nvidia/nemotron-3.5-lightning:free",
                provider_name="openrouter",
                display_name="NVIDIA Nemotron 3.5 Lightning (Free)",
                context_window=1000000,
                is_free_tier=True,
                supports_code=True,
                supports_planning=False,
                supports_structured_outputs=True,
                is_thinking_heavy=False,
                tier="fast",
            ),
            ModelCapability(
                model_id="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
                provider_name="openrouter",
                display_name="NVIDIA Nemotron 3 Nano Omni 30B (Free)",
                context_window=256000,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                is_thinking_heavy=True,
                tier="reasoning",
            ),
        ],
    },
    {
        "id": "prov-cloudflare",
        "name": "cloudflare",
        "provider_type": "cloudflare",
        "base_url": "https://api.cloudflare.com/client/v4",
        "env_key": "CLOUDFLARE_API_TOKEN",
        "disclosure": "Requests are sent to Cloudflare Workers AI using your account ID and API token.",
        "models": [
            ModelCapability(
                model_id="@cf/qwen/qwen2.5-coder-32b-instruct",
                provider_name="cloudflare",
                display_name="Qwen 2.5 Coder 32B (CF)",
                context_window=32768,
                is_free_tier=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="@cf/meta/llama-3.1-8b-instruct-fast",
                provider_name="cloudflare",
                display_name="Llama 3.1 8B Fast (CF)",
                context_window=32768,
                is_free_tier=True,
                tier="fast",
            ),
        ],
    },
    {
        "id": "prov-nvidia",
        "name": "nvidia",
        "provider_type": "openai_compatible",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "env_key": "NVIDIA_API_KEY",
        "disclosure": "Requests are sent to NVIDIA NIM API using your configured API key; models are discovered dynamically via /models.",
        "models": [],
    },
    {
        "id": "prov-huggingface",
        "name": "huggingface",
        "provider_type": "huggingface",
        "base_url": "https://router.huggingface.co/v1",
        "env_key": "HF_TOKEN",
        "disclosure": "Requests are sent to Hugging Face Inference Providers (router.huggingface.co/v1) using your Hugging Face token.",
        "models": [
            ModelCapability(
                model_id="Qwen/Qwen2.5-Coder-32B-Instruct",
                provider_name="huggingface",
                display_name="Qwen 2.5 Coder 32B (HF)",
                context_window=32768,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="Qwen/Qwen2.5-72B-Instruct",
                provider_name="huggingface",
                display_name="Qwen 2.5 72B Instruct (HF)",
                context_window=32768,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="deepseek-ai/DeepSeek-V3-0324",
                provider_name="huggingface",
                display_name="DeepSeek V3 0324 (HF)",
                context_window=65536,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="deepseek-ai/DeepSeek-R1",
                provider_name="huggingface",
                display_name="DeepSeek R1 Reasoning (HF)",
                context_window=65536,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=False,
                is_thinking_heavy=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="meta-llama/Llama-3.3-70B-Instruct",
                provider_name="huggingface",
                display_name="Llama 3.3 70B Instruct (HF)",
                context_window=65536,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                tier="reasoning",
            ),
            ModelCapability(
                model_id="Qwen/Qwen2.5-7B-Instruct",
                provider_name="huggingface",
                display_name="Qwen 2.5 7B Fast (HF)",
                context_window=32768,
                is_free_tier=True,
                supports_code=True,
                supports_planning=True,
                supports_structured_outputs=True,
                tier="fast",
            ),
        ],
    },
)


def _classify_http_error(status_code: int, body: str) -> ProviderError:
    lower = body.lower()
    if status_code == 429:
        quota = "quota" in lower or "exceeded" in lower or "insufficient" in lower
        return ProviderError(
            f"Rate limit or quota exceeded (HTTP 429): {body[:200]}",
            status_code=429,
            rate_limited=True,
            quota_exhausted=quota,
        )
    if status_code == 400 and ("context" in lower or "token" in lower or "length" in lower):
        return ProviderError(
            f"Context window exceeded (HTTP 400): {body[:200]}",
            status_code=400,
            context_exceeded=True,
        )
    if status_code in (401, 403):
        return ProviderError(f"Authentication failed (HTTP {status_code}).", status_code=status_code)
    return ProviderError(f"Provider HTTP error {status_code}: {body[:200]}", status_code=status_code)


class OnlineProviderAdapter:
    """Async HTTP adapter for an online inference provider."""

    def __init__(
        self,
        name: str,
        provider_type: str,
        base_url: str,
        timeout_seconds: float = 45.0,
        client: httpx.AsyncClient | None = None,
        allow_paid: bool = False,
    ) -> None:
        self.name = name
        self.provider_type = provider_type
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._external_client = client
        self.allow_paid = allow_paid

    def _build_client(self) -> httpx.AsyncClient:
        if self._external_client is not None:
            return self._external_client
        return httpx.AsyncClient(timeout=httpx.Timeout(self.timeout_seconds))

    async def discover_models(
        self, api_key: str, extra_config: dict[str, Any] | None = None
    ) -> list[ModelCapability]:
        cfg = extra_config or {}
        client = self._build_client()
        close_client = self._external_client is None
        try:
            if self.provider_type == "gemini":
                resp = await client.get(
                    f"{self.base_url}/models",
                    params={"key": api_key},
                )
                if resp.status_code >= 400:
                    raise _classify_http_error(resp.status_code, resp.text)
                data = resp.json()
                models: list[ModelCapability] = []
                for item in data.get("models", []):
                    methods = item.get("supportedGenerationMethods", [])
                    if "generateContent" not in methods:
                        continue
                    raw_name = str(item.get("name", "")).replace("models/", "")
                    is_free = "flash" in raw_name or "pro" in raw_name
                    models.append(
                        ModelCapability(
                            model_id=raw_name,
                            provider_name=self.name,
                            display_name=item.get("displayName", raw_name),
                            context_window=int(item.get("inputTokenLimit") or 32768),
                            is_free_tier=is_free,
                            tier="reasoning" if "pro" in raw_name else "fast",
                        )
                    )
                return models

            if not api_key or not api_key.strip():
                raise ProviderError(
                    f"Missing API key for provider '{self.name}'.",
                    status_code=401,
                )
            api_key = api_key.strip()

            if self.provider_type == "cloudflare":
                account_id = cfg.get("account_id") or os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
                if not account_id:
                    return []
                resp = await client.get(
                    f"{self.base_url}/accounts/{account_id}/ai/models/search",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
                if resp.status_code >= 400:
                    raise _classify_http_error(resp.status_code, resp.text)
                data = resp.json()
                models = []
                for item in data.get("result", [])[:40]:
                    name = str(item.get("name", ""))
                    if not name:
                        continue
                    models.append(
                        ModelCapability(
                            model_id=name,
                            provider_name=self.name,
                            display_name=name.split("/")[-1],
                            context_window=32768,
                            is_free_tier=True,
                            tier="standard",
                        )
                    )
                return models

            # OpenAI-compatible & OpenRouter
            headers = {"Authorization": f"Bearer {api_key}"}
            resp = await client.get(f"{self.base_url}/models", headers=headers)
            if resp.status_code >= 400:
                raise _classify_http_error(resp.status_code, resp.text)
            data = resp.json()
            raw_items = data.get("data", [])
            if self.provider_type != "openrouter":
                raw_items = raw_items[:60]
            models = []
            for item in raw_items:
                mid = str(item.get("id", ""))
                if not mid:
                    continue
                if self.provider_type == "openrouter":
                    pricing = item.get("pricing") or {}
                    arch = item.get("architecture") or {}
                    out_mod = [str(x).lower() for x in (arch.get("output_modalities") or ["text"])]
                    mid_low = mid.lower()
                    is_non_text_media = (
                        "audio" in out_mod
                        or "image" in out_mod
                        or "lyria" in mid_low
                        or "whisper" in mid_low
                        or "tts" in mid_low
                    )
                    is_free = (
                        mid == "openrouter/free"
                        or mid.endswith(":free")
                        or (
                            str(pricing.get("prompt", "")) == "0"
                            and str(pricing.get("completion", "")) == "0"
                        )
                    )
                    if not is_free and len(models) >= 80:
                        continue
                    supports_code = (not is_non_text_media) and ("text" in out_mod)
                    is_tiny = any(tok in mid_low for tok in ("1.7b", "1b", "0.5b", "nano")) and "30b" not in mid_low
                    supports_planning = supports_code and mid != "openrouter/free" and not is_tiny
                    supported_params = [str(x).lower() for x in (item.get("supported_parameters") or [])]
                    supports_structured = (
                        "structured_outputs" in supported_params
                        or "response_format" in supported_params
                    )
                    is_thinking_heavy = any(
                        tok in mid_low for tok in ("ultra-550b", "550b", "-r1", "reasoning")
                    )
                    if not supports_code:
                        tier = "non_code"
                    elif any(tok in mid_low for tok in ("coder", "reasoning", "ultra", "550b", "70b", "32b", "31b", "26b", "r1")):
                        tier = "reasoning"
                    elif any(tok in mid_low for tok in ("flash", "lightning", "instant")):
                        tier = "fast"
                    else:
                        tier = "standard"
                elif self.provider_type == "huggingface":
                    mid_low = mid.lower()
                    is_non_text = any(
                        tok in mid_low
                        for tok in ("whisper", "flux", "stable-diffusion", "sdxl", "tts", "embed", "rerank", "bge-")
                    )
                    if is_non_text:
                        continue
                    is_free = True
                    supports_code = True
                    supports_planning = True
                    is_thinking_heavy = any(tok in mid_low for tok in ("-r1", "qwq", "thinking", "reasoning"))
                    supports_structured = not is_thinking_heavy
                    if any(tok in mid_low for tok in ("coder", "70b", "72b", "32b", "deepseek", "r1", "qwen3", "llama-3.3")):
                        tier = "reasoning"
                    elif any(tok in mid_low for tok in ("7b", "8b", "3b", "mini", "small", "flash")):
                        tier = "fast"
                    else:
                        tier = "standard"
                else:
                    # Groq / NVIDIA / generic OpenAI-compatible
                    is_free = self.name in ("groq", "nvidia")
                    supports_code = True
                    supports_planning = True
                    supports_structured = self.name == "groq"
                    is_thinking_heavy = False
                    tier = "reasoning" if ("70b" in mid.lower() or "coder" in mid.lower()) else "fast"
                models.append(
                    ModelCapability(
                        model_id=mid,
                        provider_name=self.name,
                        display_name=item.get("name", mid),
                        context_window=int(item.get("context_length") or 32768),
                        is_free_tier=is_free,
                        supports_code=supports_code,
                        supports_planning=supports_planning,
                        supports_structured_outputs=supports_structured,
                        is_thinking_heavy=is_thinking_heavy,
                        tier=tier,
                    )
                )
            if self.provider_type == "openrouter":
                # Keep all free models first, cap total stored list at 120
                free_models = [m for m in models if m.is_free_tier]
                paid_models = [m for m in models if not m.is_free_tier][:20]
                models = free_models + paid_models
            return models
        except httpx.HTTPError as exc:
            raise ProviderError(f"Network error during model discovery: {exc}") from exc
        finally:
            if close_client:
                await client.aclose()

    async def generate(
        self,
        *,
        api_key: str,
        model: ModelCapability,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        extra_config: dict[str, Any] | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> InferenceResponse:
        cfg = extra_config or {}
        client = self._build_client()
        close_client = self._external_client is None
        started = time.perf_counter()
        try:
            if self.provider_type == "gemini":
                contents = []
                system_parts = []
                for msg in messages:
                    if msg["role"] == "system":
                        system_parts.append({"text": msg["content"]})
                    else:
                        role = "model" if msg["role"] == "assistant" else "user"
                        contents.append({"role": role, "parts": [{"text": msg["content"]}]})
                payload: dict[str, Any] = {
                    "contents": contents,
                    "generationConfig": {
                        "temperature": temperature,
                        "maxOutputTokens": max_tokens,
                    },
                }
                if system_parts:
                    payload["systemInstruction"] = {"parts": system_parts}
                resp = await client.post(
                    f"{self.base_url}/models/{model.model_id}:generateContent",
                    params={"key": api_key},
                    json=payload,
                )
                if resp.status_code >= 400:
                    raise _classify_http_error(resp.status_code, resp.text)
                data = resp.json()
                candidates = data.get("candidates") or []
                text = ""
                if candidates:
                    parts = (candidates[0].get("content") or {}).get("parts") or []
                    text = "".join(str(p.get("text", "")) for p in parts)
                usage = data.get("usageMetadata") or {}
                latency = (time.perf_counter() - started) * 1000.0
                return InferenceResponse(
                    text=text,
                    provider_name=self.name,
                    model_id=model.model_id,
                    latency_ms=round(latency, 2),
                    prompt_tokens=int(usage.get("promptTokenCount") or 0),
                    completion_tokens=int(usage.get("candidatesTokenCount") or 0),
                    is_free_tier=model.is_free_tier,
                    raw_usage=usage,
                )

            if not api_key or not api_key.strip():
                raise ProviderError(
                    f"Missing API key for provider '{self.name}'.",
                    status_code=401,
                )
            api_key = api_key.strip()
            if not self.allow_paid:
                if not model.is_free_tier:
                    raise ProviderError(
                        f"Paid model '{model.model_id}' is blocked by NEURON spending policy (allow_paid=False).",
                        status_code=403,
                    )
                if self.provider_type == "openrouter" and model.model_id != "openrouter/free" and not model.model_id.endswith(":free"):
                    raise ProviderError(
                        f"OpenRouter model '{model.model_id}' is not an explicitly verified ':free' model and is blocked.",
                        status_code=403,
                    )

            if self.provider_type == "cloudflare":
                account_id = cfg.get("account_id") or os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
                if not account_id:
                    raise ProviderError("Cloudflare account_id is required.", status_code=400)
                url = f"{self.base_url}/accounts/{account_id}/ai/v1/chat/completions"
            else:
                url = f"{self.base_url}/chat/completions"

            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            if self.provider_type == "openrouter":
                headers["HTTP-Referer"] = "https://neuron.local"
                headers["X-Title"] = "NEURON Autonomous Coding"

            body: dict[str, Any] = {
                "model": model.model_id,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_format and model.supports_structured_outputs:
                body["response_format"] = response_format

            resp = await client.post(url, headers=headers, json=body)
            if resp.status_code == 400 and "response_format" in body:
                # Model does not actually support response_format; retry once without it
                body.pop("response_format", None)
                resp = await client.post(url, headers=headers, json=body)
            if resp.status_code >= 400:
                raise _classify_http_error(resp.status_code, resp.text)
            data = resp.json()
            choices = data.get("choices") or []
            text = ""
            if choices:
                msg = choices[0].get("message") or {}
                text = str(msg.get("content") or msg.get("reasoning") or "")
            usage = data.get("usage") or {}
            latency = (time.perf_counter() - started) * 1000.0
            return InferenceResponse(
                text=text,
                provider_name=self.name,
                model_id=model.model_id,
                latency_ms=round(latency, 2),
                prompt_tokens=int(usage.get("prompt_tokens") or 0),
                completion_tokens=int(usage.get("completion_tokens") or 0),
                is_free_tier=model.is_free_tier,
                raw_usage=usage,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"Network error calling {self.name}: {exc}") from exc
        finally:
            if close_client:
                await client.aclose()

    async def stream_generate(
        self,
        *,
        api_key: str,
        model: ModelCapability,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        extra_config: dict[str, Any] | None = None,
    ) -> AsyncIterator[str]:
        """Yield text chunks via SSE where supported, falling back to single-shot."""
        if self.provider_type in ("gemini", "cloudflare"):
            res = await self.generate(
                api_key=api_key,
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                extra_config=extra_config,
            )
            if res.text:
                yield res.text
            return

        client = self._build_client()
        close_client = self._external_client is None
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=headers,
                json={
                    "model": model.model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": True,
                },
            ) as resp:
                if resp.status_code >= 400:
                    body = (await resp.aread()).decode("utf-8", errors="replace")
                    raise _classify_http_error(resp.status_code, body)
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
            raise ProviderError(f"Streaming network error for {self.name}: {exc}") from exc
        finally:
            if close_client:
                await client.aclose()


class OnlineModelRegistry:
    """Registry for online AI providers, credentials, capabilities, health, and quotas."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        keychain: MacOSKeychainStore | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.keychain = keychain or MacOSKeychainStore()
        self._http_client = http_client
        self._adapters: dict[str, OnlineProviderAdapter] = {}
        self.seed_defaults()

    def seed_defaults(self) -> None:
        with self.db_manager.transaction() as conn:
            for item in DEFAULT_PROVIDER_CONFIGS:
                models_json = json.dumps([m.to_dict() for m in item["models"]])
                cfg_json = json.dumps(
                    {
                        "env_key": item["env_key"],
                        "disclosure": item["disclosure"],
                    }
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO online_providers (
                        id, name, provider_type, base_url, enabled, allow_paid,
                        health_status, models_json, config_json
                    )
                    VALUES (?, ?, ?, ?, 1, 0, 'unconfigured', ?, ?);
                    """,
                    (
                        item["id"],
                        item["name"],
                        item["provider_type"],
                        item["base_url"],
                        models_json,
                        cfg_json,
                    ),
                )

    def register_provider(
        self,
        *,
        name: str,
        provider_type: str,
        base_url: str,
        models: list[ModelCapability] | None = None,
        enabled: bool = True,
        allow_paid: bool = False,
        config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        pid = f"prov-{name}"
        models_json = json.dumps([m.to_dict() for m in (models or [])])
        cfg_json = json.dumps(config or {})
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO online_providers (
                    id, name, provider_type, base_url, enabled, allow_paid,
                    health_status, models_json, config_json
                )
                VALUES (?, ?, ?, ?, ?, ?, 'unconfigured', ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    provider_type = excluded.provider_type,
                    base_url = excluded.base_url,
                    enabled = excluded.enabled,
                    allow_paid = excluded.allow_paid,
                    models_json = CASE WHEN excluded.models_json = '[]' THEN online_providers.models_json ELSE excluded.models_json END,
                    config_json = excluded.config_json,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now');
                """,
                (pid, name, provider_type, base_url.rstrip("/"), 1 if enabled else 0, 1 if allow_paid else 0, models_json, cfg_json),
            )
        self._adapters.pop(name, None)
        return self.get_provider(name)

    def set_api_key(self, provider_name: str, api_key: str) -> None:
        self.get_provider(provider_name)
        cleaned = api_key.strip()
        if len(cleaned) < 4:
            raise ValueError("API key must be at least 4 non-whitespace characters.")
        self.keychain.set_secret(provider_name, "api_key", cleaned)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE online_providers
                SET health_status = 'configured', quota_exhausted = 0,
                    rate_limited_until = NULL, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE name = ?;
                """,
                (provider_name,),
            )

    def get_api_key(self, provider_name: str) -> str | None:
        key = self.keychain.get_secret(provider_name, "api_key")
        if key:
            return key
        prov = self.get_provider(provider_name)
        env_key = (prov.get("config") or {}).get("env_key")
        if env_key:
            val = os.environ.get(str(env_key))
            if val:
                return val
            if str(env_key) == "HF_TOKEN":
                return os.environ.get("HUGGINGFACE_API_KEY") or None
        return None

    def delete_api_key(self, provider_name: str) -> bool:
        deleted = self.keychain.delete_secret(provider_name, "api_key")
        with self.db_manager.transaction() as conn:
            conn.execute(
                "UPDATE online_providers SET health_status = 'unconfigured' WHERE name = ?;",
                (provider_name,),
            )
        return deleted

    def set_provider_enabled(self, provider_name: str, enabled: bool) -> dict[str, Any]:
        self.get_provider(provider_name)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE online_providers
                SET enabled = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE name = ?;
                """,
                (1 if enabled else 0, provider_name),
            )
        return self.get_provider(provider_name)

    def _row_to_dict(self, row: Any) -> dict[str, Any]:
        d = dict(row)
        d["enabled"] = bool(d["enabled"])
        d["allow_paid"] = bool(d["allow_paid"])
        d["quota_exhausted"] = bool(d["quota_exhausted"])
        d["models"] = json.loads(d.pop("models_json", "[]"))
        d["config"] = json.loads(d.pop("config_json", "{}"))
        # Check credential presence without exposing secret
        env_key = d["config"].get("env_key")
        has_key = bool(self.keychain.get_secret(d["name"], "api_key")) or bool(
            env_key and os.environ.get(str(env_key))
        ) or bool(env_key == "HF_TOKEN" and os.environ.get("HUGGINGFACE_API_KEY"))
        d["has_api_key"] = has_key
        return d

    def list_providers(self) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute("SELECT * FROM online_providers ORDER BY name ASC;").fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_provider(self, provider_name: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM online_providers WHERE name = ?;", (provider_name,)
            ).fetchone()
        if not row:
            raise ValueError(f"Unknown online provider '{provider_name}'")
        return self._row_to_dict(row)

    def get_adapter(self, provider_name: str) -> OnlineProviderAdapter:
        if provider_name in self._adapters:
            return self._adapters[provider_name]
        prov = self.get_provider(provider_name)
        adapter = OnlineProviderAdapter(
            name=prov["name"],
            provider_type=prov["provider_type"],
            base_url=prov["base_url"],
            client=self._http_client,
        )
        self._adapters[provider_name] = adapter
        return adapter

    def is_provider_available(self, prov: dict[str, Any]) -> bool:
        if not prov["enabled"] or not prov["has_api_key"] or prov["quota_exhausted"]:
            return False
        rl = prov.get("rate_limited_until")
        if rl:
            try:
                until = datetime.fromisoformat(rl.replace("Z", "+00:00"))
                if until > _utcnow():
                    return False
            except ValueError:
                pass
        return True

    def list_available_models(self, include_paid: bool = False) -> list[ModelCapability]:
        out: list[ModelCapability] = []
        for prov in self.list_providers():
            if not self.is_provider_available(prov):
                continue
            for m_dict in prov["models"]:
                cap = ModelCapability.from_dict(m_dict)
                if cap.is_free_tier or (include_paid and prov["allow_paid"]):
                    out.append(cap)
        return out

    def record_success(self, provider_name: str, latency_ms: float) -> None:
        prov = self.get_provider(provider_name)
        count = int(prov["requests_count"]) + 1
        prev_avg = float(prov["avg_latency_ms"])
        new_avg = round(((prev_avg * (count - 1)) + latency_ms) / count, 2)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE online_providers
                SET health_status = 'healthy',
                    requests_count = ?,
                    avg_latency_ms = ?,
                    rate_limited_until = NULL,
                    last_checked_at = ?,
                    updated_at = ?
                WHERE name = ?;
                """,
                (count, new_avg, _utcnow_iso(), _utcnow_iso(), provider_name),
            )

    def record_failure(
        self,
        provider_name: str,
        error: ProviderError,
        cooldown_seconds: int = 60,
    ) -> None:
        prov = self.get_provider(provider_name)
        rl_until = prov.get("rate_limited_until")
        if error.rate_limited:
            rl_until = (_utcnow() + timedelta(seconds=cooldown_seconds)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE online_providers
                SET health_status = ?,
                    error_count = error_count + 1,
                    rate_limited_until = ?,
                    quota_exhausted = CASE WHEN ? THEN 1 ELSE quota_exhausted END,
                    last_checked_at = ?,
                    updated_at = ?
                WHERE name = ?;
                """,
                (
                    "degraded" if error.rate_limited else "unavailable",
                    rl_until,
                    1 if error.quota_exhausted else 0,
                    _utcnow_iso(),
                    _utcnow_iso(),
                    provider_name,
                ),
            )

    async def check_provider_health(self, provider_name: str) -> dict[str, Any]:
        prov = self.get_provider(provider_name)
        api_key = self.get_api_key(provider_name)
        if not api_key:
            return {"provider": provider_name, "healthy": False, "reason": "API key not configured"}

        adapter = self.get_adapter(provider_name)
        started = time.perf_counter()
        try:
            discovered = await adapter.discover_models(api_key, prov.get("config"))
            latency = round((time.perf_counter() - started) * 1000.0, 2)
            if discovered:
                models_json = json.dumps([m.to_dict() for m in discovered])
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        "UPDATE online_providers SET models_json = ? WHERE name = ?;",
                        (models_json, provider_name),
                    )
            self.record_success(provider_name, latency)
            return {
                "provider": provider_name,
                "healthy": True,
                "latency_ms": latency,
                "discovered_models": len(discovered),
            }
        except ProviderError as exc:
            self.record_failure(provider_name, exc)
            return {"provider": provider_name, "healthy": False, "reason": str(exc)}
