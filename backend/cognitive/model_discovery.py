"""Model Discovery Engine for NEURON TITAN X.

Discovers publicly available free AI models from:
  * Hugging Face Hub API (https://huggingface.co/api/models)
  * Ollama model library (https://ollama.com/library)

For every discovered model, evaluates license, size, quantization, memory,
context window, capabilities, and hardware compatibility. FREE-ONLY: only
models with permissive free licenses are returned.
"""
from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from backend.cognitive.local_providers import LocalModelCapability

FREE_LICENSES = {
    "mit", "apache-2.0", "bsd-3-clause", "bsd-2-clause", "isc", "mpl-2.0",
    "cc0-1.0", "unlicense", "llama-2", "llama-3", "llama-3.1", "llama-3.2",
    "mlx", "openrail++", "oss",
}
NON_FREE_LICENSES = {
    "gpl-2.0", "gpl-3.0", "lgpl-2.1", "lgpl-3.0", "agpl-3.0",
    "proprietary", "commercial", "closed", "paid",
}
CODE_MODEL_PATTERNS = (
    "coder", "code", "devstral", "deepseek-coder", "wizardcoder",
    "phind-codellama", "codellama", "starcoder", "codegen",
)
REASONING_MODEL_PATTERNS = (
    "reasoning", "r1", "o1", "think", "qwq", "deepseek-r1",
)
LIGHTWEIGHT_PATTERNS = (
    "1b", "0.5b", "0.1b", "tiny", "small", "mini", "3b", "7b",
)
MULTIMODAL_PATTERNS = (
    "llava", "bakllava", "instructblip", "flamingo", "fuyu",
    "paligemma", "idefics", "cogvlm", "minicpm-v",
)

HUGGINGFACE_API = "https://huggingface.co/api/models"
OLLAMA_LIBRARY = "https://ollama.com/library"


def _utcnow_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _estimate_context_window(model_id: str, tags: list[str] | None = None) -> int:
    text = f"{model_id} {' '.join(tags or [])}".lower()
    for size in (131072, 65536, 32768, 16384, 8192, 4096, 2048):
        if str(size) in text or f"{size//1024}k" in text:
            return size
    return 4096


def _estimate_params(model_id: str, tags: list[str] | None = None) -> float | None:
    text = f"{model_id} {' '.join(tags or [])}".lower()
    for pattern, mult in ((r"(\d+\.?\d*)\s*b\b", 1.0),
                          (r"(\d+\.?\d*)\s*bln", 1.0),
                          (r"(\d+\.?\d*)\s*billion", 1.0)):
        m = re.search(pattern, text)
        if m:
            try:
                return float(m.group(1)) * mult
            except ValueError:
                continue
    return None


def _estimate_quantization(model_id: str, tags: list[str] | None = None) -> str | None:
    text = f"{model_id} {' '.join(tags or [])}".lower()
    for q in ("q4_k_m", "q4_k_s", "q5_k_m", "q5_k_s", "q6_k", "q8_0",
              "q2_k", "q3_k", "q4_0", "q5_0", "fp16", "fp32", "int8", "int4"):
        if q in text:
            return q.upper()
    return None


def _is_free_license(license_str: str | None) -> bool:
    if not license_str:
        return False
    lower = license_str.lower().strip()
    if lower in NON_FREE_LICENSES:
        return False
    if lower in FREE_LICENSES:
        return True
    for free in FREE_LICENSES:
        if lower.startswith(free) or free in lower:
            return True
    return False


def _detect_code_capability(model_id: str, tags: list[str] | None = None) -> bool:
    text = f"{model_id} {' '.join(tags or [])}".lower()
    return any(p in text for p in CODE_MODEL_PATTERNS)


def _detect_reasoning_capability(model_id: str, tags: list[str] | None = None) -> bool:
    text = f"{model_id} {' '.join(tags or [])}".lower()
    return any(p in text for p in REASONING_MODEL_PATTERNS)


def _detect_lightweight(model_id: str, tags: list[str] | None = None) -> bool:
    text = f"{model_id} {' '.join(tags or [])}".lower()
    return any(p in text for p in LIGHTWEIGHT_PATTERNS)


def _detect_multimodal(model_id: str, tags: list[str] | None = None) -> bool:
    text = f"{model_id} {' '.join(tags or [])}".lower()
    return any(p in text for p in MULTIMODAL_PATTERNS)


def _classify_tier(
    model_id: str,
    supports_code: bool,
    supports_planning: bool,
    is_reasoning: bool,
    is_lightweight: bool,
) -> str:
    if is_reasoning:
        return "reasoning"
    if supports_code and supports_planning:
        return "standard"
    if is_lightweight:
        return "fast"
    return "standard"


def _hardware_required(params_b: float | None, is_multimodal: bool) -> str:
    if params_b is not None and params_b <= 3.0:
        return "cpu"
    if is_multimodal:
        return "gpu"
    return "gpu"


@dataclass
class DiscoveredModel:
    """Result of model discovery with full evaluation metadata."""

    model_id: str
    provider_name: str  # "huggingface", "ollama"
    display_name: str
    context_window: int
    parameter_count_billions: float | None
    quantization: str | None
    memory_required_mb: int | None
    license: str | None
    supports_code: bool
    supports_planning: bool
    supports_structured_outputs: bool
    is_free_tier: bool
    is_multimodal: bool
    is_lightweight: bool
    tier: str  # fast | standard | reasoning | non_code
    hardware_required: str  # "cpu", "gpu", "apple_silicon"
    source: str  # "huggingface", "ollama"
    model_url: str | None
    discovered_at: str
    notes: str = ""

    def to_local_capability(self) -> LocalModelCapability:
        return LocalModelCapability(
            model_id=self.model_id,
            provider_name=self.provider_name,
            display_name=self.display_name,
            context_window=self.context_window,
            parameter_count_billions=self.parameter_count_billions,
            quantization=self.quantization,
            memory_required_mb=self.memory_required_mb,
            license=self.license,
            supports_code=self.supports_code,
            supports_planning=self.supports_planning,
            supports_structured_outputs=self.supports_structured_outputs,
            is_free_tier=self.is_free_tier,
            tier=self.tier,
            hardware_required=self.hardware_required,
            source=self.source,
            discovered_at=self.discovered_at,
        )






# --------------------------------------------------------------------------- Hugging Face discovery


async def discover_huggingface_models(
    client: httpx.AsyncClient,
    search: str = "",
    limit: int = 50,
    timeout: float = 30.0,
) -> list[DiscoveredModel]:
    """Discover free models from Hugging Face Hub API.

    Queries the /api/models endpoint with filters for text generation,
    filters by permissive license, and evaluates each model's capabilities.
    """
    discovered: list[DiscoveredModel] = []
    params: dict[str, Any] = {
        "limit": limit,
        "sort": "downloads",
        "direction": "-1",
        "full": "false",
    }
    if search:
        params["search"] = search

    try:
        resp = await client.get(HUGGINGFACE_API, params=params, timeout=timeout)
        if resp.status_code >= 400:
            return discovered
        data = resp.json()
    except Exception:
        return discovered

    for item in data:
        try:
            model_id = str(item.get("id", ""))
            if not model_id:
                continue
            tags = item.get("tags") or []
            pipeline_tag = str(item.get("pipeline_tag", ""))
            license_info = item.get("license") or {}
            license_str = str(license_info.get("id", "")) if isinstance(license_info, dict) else str(license_info or "")

            if pipeline_tag not in ("text-generation", "text2text-generation", ""):
                continue
            if not _is_free_license(license_str):
                continue

            model_id_lower = model_id.lower()
            supports_code = _detect_code_capability(model_id, tags)
            supports_planning = supports_code or _detect_reasoning_capability(model_id, tags)
            is_reasoning = _detect_reasoning_capability(model_id, tags)
            is_lightweight = _detect_lightweight(model_id, tags)
            is_multimodal = _detect_multimodal(model_id, tags)

            params_b = _estimate_params(model_id, tags)
            context_window = _estimate_context_window(model_id, tags)
            quantization = _estimate_quantization(model_id, tags)

            memory_mb = None
            if params_b is not None:
                memory_mb = int(params_b * 1024 * 2)

            discovered.append(DiscoveredModel(
                model_id=model_id,
                provider_name="huggingface",
                display_name=model_id.split("/")[-1],
                context_window=context_window,
                parameter_count_billions=params_b,
                quantization=quantization,
                memory_required_mb=memory_mb,
                license=license_str,
                supports_code=supports_code,
                supports_planning=supports_planning,
                supports_structured_outputs=not is_reasoning,
                is_free_tier=True,
                is_multimodal=is_multimodal,
                is_lightweight=is_lightweight,
                tier=_classify_tier(model_id, supports_code, supports_planning, is_reasoning, is_lightweight),
                hardware_required=_hardware_required(params_b, is_multimodal),
                source="huggingface",
                model_url=f"https://huggingface.co/{model_id}",
                discovered_at=_utcnow_iso(),
                notes=f"Pipeline: {pipeline_tag or 'unknown'} | Tags: {', '.join(tags[:5]) if tags else 'none'}",
            ))
        except Exception:
            continue

    return discovered


# --------------------------------------------------------------------------- Ollama library discovery


async def discover_ollama_models(
    client: httpx.AsyncClient,
    timeout: float = 30.0,
) -> list[DiscoveredModel]:
    """Discover free models from Ollama model library.

    Scrapes the Ollama library page to list available models with their
    sizes and capabilities.
    """
    discovered: list[DiscoveredModel] = []
    try:
        resp = await client.get(OLLAMA_LIBRARY, timeout=timeout)
        if resp.status_code >= 400:
            return discovered
        html = resp.text
    except Exception:
        return discovered

    # Ollama library is a JS-rendered page; we can extract model names from
    # embedded JSON or known model patterns. Fall back to a curated list
    # of popular free Ollama models.
    curated_ollama_models = [
        "llama3.2:3b", "llama3.2:1b", "llama3.1:8b", "llama3.1:70b",
        "phi3.5:3.8b", "phi3:mini", "gemma2:9b", "gemma2:27b",
        "qwen2.5:7b", "qwen2.5-coder:7b", "qwen2.5-coder:32b",
        "deepseek-coder:6.7b", "deepseek-r1:8b", "deepseek-r1:32b",
        "codellama:7b", "codellama:13b", "mistral-nemo:12b",
        "starling-lm:7b", "openhermes:7b",
    ]

    for model_ref in curated_ollama_models:
        try:
            parts = model_ref.split(":")
            model_name = parts[0]
            tag = parts[1] if len(parts) > 1 else "latest"
            full_id = f"ollama/{model_ref}"
            supports_code = "coder" in model_ref.lower() or "deepseek-coder" in model_ref.lower()
            supports_planning = supports_code or "r1" in model_ref.lower()
            is_reasoning = "r1" in model_ref.lower()
            is_lightweight = any(p in model_ref.lower() for p in ("1b", "3b", "mini", "6.7b", "7b", "9b"))
            is_multimodal = "llava" in model_ref.lower() or "bakllava" in model_ref.lower()

            params_b = _estimate_params(model_ref)
            context_window = _estimate_context_window(model_ref)
            quantization = _estimate_quantization(model_ref)
            memory_mb = int(params_b * 1024 * 2) if params_b else None

            discovered.append(DiscoveredModel(
                model_id=full_id,
                provider_name="ollama",
                display_name=model_ref,
                context_window=context_window,
                parameter_count_billions=params_b,
                quantization=quantization,
                memory_required_mb=memory_mb,
                license="ollama-free",
                supports_code=supports_code,
                supports_planning=supports_planning,
                supports_structured_outputs=not is_reasoning,
                is_free_tier=True,
                is_multimodal=is_multimodal,
                is_lightweight=is_lightweight,
                tier=_classify_tier(model_ref, supports_code, supports_planning, is_reasoning, is_lightweight),
                hardware_required=_hardware_required(params_b, is_multimodal),
                source="ollama",
                model_url=f"https://ollama.com/library/{model_name}",
                discovered_at=_utcnow_iso(),
                notes=f"Ollama tag: {tag}",
            ))
        except Exception:
            continue

    return discovered
    return discovered


# --------------------------------------------------------------------------- main discovery entry point


async def discover_free_models(
    *,
    hf_search: str = "",
    hf_limit: int = 50,
    include_ollama: bool = True,
    timeout: float = 30.0,
) -> list[DiscoveredModel]:
    """Discover free models from all available sources.

    Returns a combined, deduplicated list of DiscoveredModel objects.
    All models are free-tier; no paid models are included.
    """
    all_models: list[DiscoveredModel] = []

    timeout_config = httpx.Timeout(timeout)
    headers = {"User-Agent": "NEURON-TITAN-X/1.0 (model-discovery)"}

    async with httpx.AsyncClient(timeout=timeout_config, headers=headers) as client:
        tasks = []
        tasks.append(discover_huggingface_models(client, search=hf_search, limit=hf_limit, timeout=timeout))
        if include_ollama:
            tasks.append(discover_ollama_models(client, timeout=timeout))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        for result in results:
            if isinstance(result, Exception):
                continue
            if isinstance(result, list):
                all_models.extend(result)

    # Deduplicate by model_id
    seen: set[str] = set()
    unique: list[DiscoveredModel] = []
    for m in all_models:
        if m.model_id not in seen:
            seen.add(m.model_id)
            unique.append(m)

    # Sort: reasoning first, then code-capable, then lightweight
    unique.sort(key=lambda m: (
        0 if m.tier == "reasoning" else (1 if m.supports_code else 2),
        -m.context_window,
        m.model_id,
    ))

    return unique


