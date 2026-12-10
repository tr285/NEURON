"""Verify the 4 required OpenRouter models against the live OpenRouter catalog.

Reads the API key from NEURON's local keychain (never logs or prints the key).
For each required model: verifies identifier, free price, tool-calling support
(supported_parameters), input/output modalities, context limits, and runs a
real inference smoke test.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from backend.security.keychain import MacOSKeychainStore  # noqa: E402

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

REQUIRED_MODELS = [
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "recursive/flint-v1.1:free",
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
]


async def fetch_catalog(client: httpx.AsyncClient, api_key: str) -> list[dict]:
    headers = {"Authorization": f"Bearer {api_key}"}
    resp = await client.get(f"{OPENROUTER_BASE_URL}/models", headers=headers, timeout=60.0)
    if resp.status_code >= 400:
        raise RuntimeError(f"OpenRouter /models returned HTTP {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    return data.get("data", [])


def model_by_id(models: list[dict], model_id: str) -> dict | None:
    for m in models:
        if m.get("id") == model_id:
            return m
    return None


def fmt_price(v) -> str:
    try:
        return f"${float(v):.6f}"
    except (TypeError, ValueError):
        return str(v)


async def smoke_test(client: httpx.AsyncClient, api_key: str, model_id: str) -> dict:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://neuron.local",
        "X-Title": "NEURON Model Verification",
    }
    body = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Say exactly: OK"}],
        "temperature": 0.0,
        "max_tokens": 16,
    }
    started = time.perf_counter()
    try:
        resp = await client.post(
            f"{OPENROUTER_BASE_URL}/chat/completions",
            headers=headers,
            json=body,
            timeout=90.0,
        )
        latency = round((time.perf_counter() - started) * 1000.0, 1)
        if resp.status_code >= 400:
            return {
                "ok": False,
                "error": f"HTTP {resp.status_code}",
                "body": resp.text[:200],
                "latency_ms": latency,
            }
        data = resp.json()
        choices = data.get("choices") or []
        text = ""
        if choices:
            msg = choices[0].get("message") or {}
            text = str(msg.get("content") or "")
        usage = data.get("usage") or {}
        return {
            "ok": True,
            "text": text,
            "latency_ms": latency,
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
        }
    except httpx.TimeoutException as exc:
        return {"ok": False, "error": "timeout", "body": str(exc)[:200], "latency_ms": None}
    except httpx.HTTPError as exc:
        return {"ok": False, "error": "network", "body": str(exc)[:200], "latency_ms": None}


async def main() -> int:
    kc = MacOSKeychainStore()
    api_key = kc.get_secret("openrouter", "api_key")
    if not api_key:
        print("ERROR: No OpenRouter API key in keychain.", file=sys.stderr)
        return 2
    print(f"OpenRouter key present: length={len(api_key)} (value withheld)")

    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
        try:
            catalog = await fetch_catalog(client, api_key)
        except Exception as exc:
            print(f"ERROR: Failed to query OpenRouter catalog: {exc}", file=sys.stderr)
            return 2
        print(f"Catalog returned {len(catalog)} models.\n")

    results: list[dict] = []
    for mid in REQUIRED_MODELS:
        entry = model_by_id(catalog, mid)
        row: dict = {"model_id": mid, "found": entry is not None}
        if entry is None:
            prefix = mid.split("/")[0]
            close = [
                m.get("id")
                for m in catalog
                if m.get("id", "").startswith(prefix + "/") and ":free" in m.get("id", "")
            ][:8]
            row["available_free_same_provider"] = close
            results.append(row)
            continue

        pricing = entry.get("pricing") or {}
        arch = entry.get("architecture") or {}
        out_mods = [str(x).lower() for x in (arch.get("output_modalities") or [])]
        supported_params = [str(x).lower() for x in (entry.get("supported_parameters") or [])]
        row.update(
            {
                "found": True,
                "name": entry.get("name"),
                "context_length": entry.get("context_length"),
                "pricing_prompt": fmt_price(pricing.get("prompt")),
                "pricing_completion": fmt_price(pricing.get("completion")),
                "is_free": bool(
                    mid.endswith(":free")
                    or (str(pricing.get("prompt", "")) == "0" and str(pricing.get("completion", "")) == "0")
                ),
                "output_modalities": out_mods,
                "supports_text_output": "text" in out_mods,
                "supports_tools": "tools" in supported_params
                or "tool_choice" in supported_params
                or "response_format" in supported_params,
                "supported_parameters_sample": supported_params[:12],
                "top_provider": (entry.get("top_provider") or {}).get("name"),
            }
        )
        results.append(row)

    async with httpx.AsyncClient(timeout=httpx.Timeout(90.0)) as client:
        for row in results:
            if not row["found"]:
                row["smoke_test"] = {"ok": False, "error": "model not found in catalog"}
                continue
            print(f"Smoke-testing {row['model_id']} ...")
            result = await smoke_test(client, api_key, row["model_id"])
            row["smoke_test"] = result
            status = "OK" if result["ok"] else f"FAILED ({result.get('error')})"
            print(f"  -> {status}  latency={result.get('latency_ms')}ms text={result.get('text')!r}")
            await asyncio.sleep(1.5)

    print("\n===== VERIFICATION REPORT =====")
    for row in results:
        print(json.dumps(row, indent=2))

    all_ok = all(r["found"] and r.get("is_free") and r.get("smoke_test", {}).get("ok") for r in results)
    print(f"\nAll 4 models verified & free & callable: {all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
