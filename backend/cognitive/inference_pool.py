"""Shared Inference Pool for NEURON TITAN X.

Provides bounded-concurrency inference workers shared across all 120 employees.
Instead of 120 separate LLM processes, employees submit inference requests to
a central pool with bounded concurrency, priority queues, dedup, rate-limit
tracking, model pooling, cancellation, and full audit logging.
"""
from __future__ import annotations

import asyncio
import heapq
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from backend.cognitive.local_providers import LocalModelAdapter
from backend.cognitive.online_registry import (
    InferenceResponse,
    ProviderError,
)
from backend.cognitive.router import ModelRouter, ModelUnavailableError


class InferencePriority(int, Enum):
    HIGH = 0
    NORMAL = 5
    LOW = 10


class InferenceRequestStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


@dataclass
class InferenceRequest:
    """A single inference request submitted to the pool."""

    id: str
    employee_id: str
    employee_name: str
    department_id: str
    messages: list[dict[str, str]]
    model_id: str | None = None
    provider_name: str | None = None
    priority: int = InferencePriority.NORMAL
    status: InferenceRequestStatus = InferenceRequestStatus.QUEUED
    temperature: float = 0.2
    max_tokens: int = 1024
    allow_paid: bool = False
    depends_on: list[str] = field(default_factory=list)
    delegation_chain: list[str] = field(default_factory=list)
    result: InferenceResponse | None = None
    error_message: str = ""
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    completed_at: float | None = None
    latency_ms: float = 0.0

    def heap_key(self) -> tuple[int, float, str]:
        return (self.priority, self.created_at, self.id)


@dataclass
class PoolMetrics:
    """Aggregate metrics for the inference pool."""

    total_requests: int = 0
    completed_requests: int = 0
    failed_requests: int = 0
    cancelled_requests: int = 0
    blocked_requests: int = 0
    concurrent_requests_peak: int = 0
    total_latency_ms: float = 0.0
    by_provider: dict[str, int] = field(default_factory=dict)
    by_model: dict[str, int] = field(default_factory=dict)
    rate_limited_count: int = 0
    local_fallback_count: int = 0


class InferencePool:
    """Central bounded-concurrency inference pool shared by all employees.

    Design:
      * One pool instance for the entire company (not 120 separate processes)
      * Bounded concurrent model requests (default 4 for free tier)
      * Priority queues; independent non-LLM work can run outside the pool
      * Duplicate request prevention
      * Provider rate-limit tracking
      * Local deterministic fallback when cloud quotas exhausted
    """

    def __init__(
        self,
        *,
        model_router: ModelRouter,
        max_concurrent_requests: int = 4,
        enable_local_fallback: bool = True,
    ) -> None:
        self.model_router = model_router
        self.max_concurrent_requests = max_concurrent_requests
        self.enable_local_fallback = enable_local_fallback

        self._queue: list[InferenceRequest] = []
        self._requests: dict[str, InferenceRequest] = {}
        self._seen_request_keys: set[str] = set()
        self._cancelled: set[str] = set()

        self._sem = asyncio.Semaphore(max_concurrent_requests)
        self._lock = asyncio.Lock()
        self._queue_condition = asyncio.Condition(self._lock)

        self._running = False
        self._workers: list[asyncio.Task] = []
        self._active_slots: dict[str, float] = {}

        self._local_adapters: dict[str, LocalModelAdapter] = {}

        self.metrics = PoolMetrics()

    async def start(self, num_workers: int = 4) -> None:
        if self._running:
            return
        self._running = True
        for i in range(num_workers):
            self._workers.append(
                asyncio.create_task(self._worker_loop(f"pool-worker-{i}"), name=f"inference-pool-{i}")
            )

    async def stop(self) -> None:
        self._running = False
        for w in self._workers:
            w.cancel()
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers = []
        for adapter in self._local_adapters.values():
            try:
                await adapter.close()
            except Exception:
                pass
        self._local_adapters = {}

    # ------------------------------------------------------------------ submit
    async def submit(
        self,
        *,
        employee_id: str,
        employee_name: str,
        department_id: str,
        messages: list[dict[str, str]],
        model_id: str | None = None,
        provider_name: str | None = None,
        priority: int = InferencePriority.NORMAL,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        allow_paid: bool = False,
        depends_on: list[str] | None = None,
        delegation_chain: list[str] | None = None,
    ) -> dict[str, Any]:
        """Submit an inference request to the pool. Returns request summary."""
        dedup_key = f"{employee_id}:{hash(tuple((m['role'], m['content']) for m in messages))}"
        async with self._lock:
            if dedup_key in self._seen_request_keys:
                return {
                    "status": "duplicate",
                    "request_id": None,
                    "reason": "A similar inference request from this employee already exists.",
                }
            self._seen_request_keys.add(dedup_key)

        chain = list(delegation_chain or [])
        if employee_id in chain:
            return {
                "status": "blocked",
                "request_id": None,
                "reason": f"Circular delegation detected: employee {employee_id} in its own chain.",
            }

        req = InferenceRequest(
            id=f"inf-{uuid.uuid4().hex[:12]}",
            employee_id=employee_id,
            employee_name=employee_name,
            department_id=department_id,
            messages=messages,
            model_id=model_id,
            provider_name=provider_name,
            priority=priority,
            temperature=temperature,
            max_tokens=max_tokens,
            allow_paid=allow_paid,
            depends_on=list(depends_on or []),
            delegation_chain=chain + [employee_id],
        )

        async with self._lock:
            self._requests[req.id] = req
            heapq.heappush(self._queue, req)
            self.metrics.total_requests += 1
            self._record_peak()
        self._queue_condition.notify_all()

        return {
            "status": "queued",
            "request_id": req.id,
            "employee_id": employee_id,
            "priority": req.priority,
        }

    def cancel(self, request_id: str) -> dict[str, Any]:
        """Cancel a queued or running inference request."""
        if request_id in self._cancelled:
            return {"request_id": request_id, "status": "cancelled", "cancelled": True}
        req = self._requests.get(request_id)
        if not req:
            return {"request_id": request_id, "status": "not_found", "cancelled": False}
        if req.status in (
            InferenceRequestStatus.COMPLETED,
            InferenceRequestStatus.FAILED,
            InferenceRequestStatus.CANCELLED,
        ):
            return {"request_id": request_id, "status": req.status.value, "cancelled": False}
        req.status = InferenceRequestStatus.CANCELLED
        req.completed_at = time.time()
        self._cancelled.add(request_id)
        self.metrics.cancelled_requests += 1
        return {"request_id": request_id, "status": "cancelled", "cancelled": True}

    # ------------------------------------------------------------------ worker loop
    async def _worker_loop(self, worker_name: str) -> None:
        while self._running:
            async with self._queue_condition:
                req = await self._pop_runnable()
                if req is None:
                    try:
                        await asyncio.wait_for(self._queue_condition.wait(), timeout=0.5)
                    except asyncio.TimeoutError:
                        continue
                    continue
            try:
                await self._execute_request(req)
            except asyncio.CancelledError:
                req.status = InferenceRequestStatus.CANCELLED
                raise
            except Exception as exc:  # noqa: BLE001
                req.status = InferenceRequestStatus.FAILED
                req.error_message = str(exc)
                req.completed_at = time.time()
                self.metrics.failed_requests += 1

    async def _pop_runnable(self) -> InferenceRequest | None:
        while self._queue:
            candidate = self._queue[0]
            if candidate.status in (
                InferenceRequestStatus.COMPLETED,
                InferenceRequestStatus.FAILED,
                InferenceRequestStatus.CANCELLED,
            ):
                heapq.heappop(self._queue)
                continue
            dep_ok = all(
                self._requests.get(d, InferenceRequest(id=d, status=InferenceRequestStatus.COMPLETED)).status
                == InferenceRequestStatus.COMPLETED
                for d in candidate.depends_on
            )
            if not dep_ok:
                break
            heapq.heappop(self._queue)
            return candidate
        return None

    # ------------------------------------------------------------------ execution
    async def _execute_request(self, req: InferenceRequest) -> None:
        req.status = InferenceRequestStatus.RUNNING
        req.started_at = time.time()
        self._record_peak()
        slot_id = id(req)
        self._active_slots[slot_id] = req.started_at

        try:
            async with self._sem:
                self.metrics.by_provider[req.provider_name or "unknown"] = (
                    self.metrics.by_provider.get(req.provider_name or "unknown", 0) + 1
                )
                self.metrics.by_model[req.model_id or "unknown"] = (
                    self.metrics.by_model.get(req.model_id or "unknown", 0) + 1
                )

                started = time.perf_counter()
                try:
                    response = await self.model_router.route_and_generate(
                        messages=req.messages,
                        preferred_provider=req.provider_name,
                        preferred_model=req.model_id,
                        allow_paid=req.allow_paid,
                        temperature=req.temperature,
                        max_tokens=req.max_tokens,
                    )
                    latency = round((time.perf_counter() - started) * 1000.0, 1)
                    req.latency_ms = latency
                    self.metrics.total_latency_ms += latency
                    self.metrics.completed_requests += 1
                except ModelUnavailableError as exc:
                    if self.enable_local_fallback:
                        try:
                            response = await self._local_fallback(req.messages, req.model_id)
                            latency = round((time.perf_counter() - started) * 1000.0, 1)
                            req.latency_ms = latency
                            self.metrics.completed_requests += 1
                            self.metrics.local_fallback_count += 1
                        except ModelUnavailableError as exc2:
                            self.metrics.failed_requests += 1
                            self.metrics.blocked_requests += 1
                            req.status = InferenceRequestStatus.BLOCKED
                            req.error_message = f"Primary and fallback unavailable: {exc}; {exc2}"
                            req.completed_at = time.time()
                            return
                    else:
                        self.metrics.failed_requests += 1
                        self.metrics.blocked_requests += 1
                        req.status = InferenceRequestStatus.BLOCKED
                        req.error_message = str(exc)
                        req.completed_at = time.time()
                        return
                except ProviderError as exc:
                    if exc.rate_limited or exc.quota_exhausted:
                        self.metrics.rate_limited_count += 1
                        self.metrics.blocked_requests += 1
                        req.status = InferenceRequestStatus.BLOCKED
                        req.error_message = f"Rate limited / quota exhausted: {exc}"
                        req.completed_at = time.time()
                        return
                    self.metrics.failed_requests += 1
                    req.status = InferenceRequestStatus.FAILED
                    req.error_message = str(exc)
                    req.completed_at = time.time()
                    return

                req.result = response
                req.status = InferenceRequestStatus.COMPLETED
                req.completed_at = time.time()
        finally:
            self._active_slots.pop(slot_id, None)

    async def _local_fallback(
        self,
        messages: list[dict[str, str]],
        preferred_model: str | None = None,
    ) -> InferenceResponse:
        adapter = await self._get_local_adapter(preferred_model)
        if adapter is None:
            raise ModelUnavailableError(
                "No local inference adapter available for fallback. "
                "Install llama.cpp server, Ollama, mlx-lm, or onnxruntime."
            )
        try:
            return await adapter.generate(messages=messages, temperature=0.2, max_tokens=1024)
        except Exception as exc:  # noqa: BLE001
            raise ModelUnavailableError(f"Local fallback failed: {exc}") from exc

    async def _get_local_adapter(self, preferred_model: str | None = None) -> LocalModelAdapter | None:
        if preferred_model:
            for adapter in self._local_adapters.values():
                if adapter.model_id == preferred_model:
                    return adapter
        for adapter in self._local_adapters.values():
            if adapter.is_configured:
                return adapter
        return None

    def _record_peak(self) -> None:
        active = len(self._active_slots)
        if active > self.metrics.concurrent_requests_peak:
            self.metrics.concurrent_requests_peak = active

    # ------------------------------------------------------------------ queries
    def get_request(self, request_id: str) -> dict[str, Any]:
        req = self._requests.get(request_id)
        if not req:
            raise KeyError(f"Inference request '{request_id}' not found.")
        return {
            "request_id": req.id,
            "employee_id": req.employee_id,
            "employee_name": req.employee_name,
            "department_id": req.department_id,
            "model_id": req.model_id,
            "provider_name": req.provider_name,
            "priority": req.priority,
            "status": req.status.value,
            "latency_ms": req.latency_ms,
            "error_message": req.error_message,
            "created_at": req.created_at,
            "started_at": req.started_at,
            "completed_at": req.completed_at,
            "result_text": req.result.text if req.result else None,
            "result_model": req.result.model_id if req.result else None,
        }

    def list_requests(self, limit: int = 100) -> list[dict[str, Any]]:
        out = []
        for req in sorted(self._requests.values(), key=lambda x: x.created_at, reverse=True)[:limit]:
            out.append(self.get_request(req.id))
        return out

    def get_metrics(self) -> PoolMetrics:
        return self.metrics

    def get_pool_status(self) -> dict[str, Any]:
        return {
            "running": self._running,
            "max_concurrent_requests": self.max_concurrent_requests,
            "active_slots": len(self._active_slots),
            "queued": sum(1 for r in self._requests.values() if r.status == InferenceRequestStatus.QUEUED),
            "running_count": sum(1 for r in self._requests.values() if r.status == InferenceRequestStatus.RUNNING),
            "completed": self.metrics.completed_requests,
            "failed": self.metrics.failed_requests,
            "cancelled": self.metrics.cancelled_requests,
            "blocked": self.metrics.blocked_requests,
            "concurrent_peak": self.metrics.concurrent_requests_peak,
            "total_requests": self.metrics.total_requests,
            "rate_limited": self.metrics.rate_limited_count,
            "local_fallback": self.metrics.local_fallback_count,
            "by_provider": dict(self.metrics.by_provider),
            "by_model": dict(self.metrics.by_model),
        }


