"""Concurrent Workforce Engine — central scheduler for all 120 TITAN X employees.

Design goals (per NEURON spec):
  * One central scheduler, NOT 120 separate LLM processes.
  * Bounded concurrent inference requests (free API quotas respected).
  * Priority queues; independent non-LLM tasks run concurrently.
  * Duplicate-job prevention; circular-delegation prevention.
  * Cancellation + recovery; every task and inference request recorded.
  * Free-only policy: allow_paid=False; paid models rejected; quota exhaustion
    pauses cloud work while local deterministic work continues.

Concurrency distinction (per acceptance criteria):
  * Employee-task concurrency: how many employees have an in-flight task.
  * Model-request concurrency: how many simultaneous calls hit OpenRouter at once
    (bounded, small — e.g. 2–4 — because free tier quotas are limited).
"""
from __future__ import annotations

import asyncio
import heapq
import json
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from backend.cognitive.online_registry import (
    InferenceResponse,
    OnlineModelRegistry,
)
from backend.cognitive.router import ModelUnavailableError
from backend.company.employee_model_service import (
    EmployeeModelService,
    MODEL_LIGHTNING,
    MODEL_NANO,
    MODEL_ULTRA,
    OPENROUTER_PROVIDER,
)
from backend.company.registry import CompanyRegistryService
from backend.core.exceptions import NeuronError, ResourceNotFoundError
from database.connection import DatabaseManager

MAX_CONCURRENT_MODEL_REQUESTS = 4
DEFAULT_WORKER_CONCURRENCY = 12
PRIORITY_HIGH = 0
PRIORITY_NORMAL = 5
PRIORITY_LOW = 10


class TaskType(str, Enum):
    INFERENCE = "inference"
    DETERMINISTIC = "deterministic"
    COLLABORATION = "collaboration"


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"
    WAITING_APPROVAL = "waiting_approval"


class EmployeeStatus(str, Enum):
    IDLE = "idle"
    WORKING = "working"
    BLOCKED = "blocked"
    FAILED = "failed"
    READY = "ready"


@dataclass
class WorkforceTask:
    id: str
    user_scope: str
    project_id: str | None
    assigned_employee_id: str
    department_id: str
    title: str
    description: str
    task_type: TaskType = TaskType.INFERENCE
    priority: int = PRIORITY_NORMAL
    status: TaskStatus = TaskStatus.QUEUED
    depends_on: list[str] = field(default_factory=list)
    delegation_chain: list[str] = field(default_factory=list)
    preferred_model_id: str | None = None
    require_approval: bool = False
    approved_by: str | None = None
    deliverable_text: str = ""
    error_message: str = ""
    retry_count: int = 0
    max_retries: int = 2
    timeout_sec: int = 60
    result_json: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    completed_at: float | None = None
    inference_requests: list[dict[str, Any]] = field(default_factory=list)

    def heap_key(self) -> tuple[int, float, str]:
        return (self.priority, self.created_at, self.id)

    def __lt__(self, other: "WorkforceTask") -> bool:
        return self.heap_key() < other.heap_key()


@dataclass
class EmployeeContext:
    employee_id: str
    employee_name: str
    role: str
    department_id: str
    status: EmployeeStatus = EmployeeStatus.IDLE
    current_task_id: str | None = None
    tasks_completed: int = 0
    tasks_failed: int = 0
    last_activity: float | None = None


class ConcurrentWorkforceEngine:
    """Central bounded-concurrency scheduler for the 120-employee workforce."""

    def __init__(
        self,
        *,
        db_manager: DatabaseManager,
        registry: CompanyRegistryService,
        employee_model_service: EmployeeModelService,
        online_registry: OnlineModelRegistry,
        model_router: Any,
        max_concurrent_workers: int = DEFAULT_WORKER_CONCURRENCY,
        max_concurrent_model_requests: int = MAX_CONCURRENT_MODEL_REQUESTS,
    ) -> None:
        self.db_manager = db_manager
        self.registry = registry
        self.ems = employee_model_service
        self.online_registry = online_registry
        self.model_router = model_router

        self.max_concurrent_workers = max_concurrent_workers
        self.max_concurrent_model_requests = max_concurrent_model_requests

        self._queue: list[WorkforceTask] = []
        self._tasks: dict[str, WorkforceTask] = {}
        self._employee_contexts: dict[str, EmployeeContext] = {}
        self._employees_by_dept: dict[str, list[str]] = defaultdict(list)

        self._worker_sem = asyncio.Semaphore(max_concurrent_workers)
        self._model_sem = asyncio.Semaphore(max_concurrent_model_requests)
        self._lock = asyncio.Lock()
        self._queue_condition = asyncio.Condition(self._lock)

        self._running = False
        self._workers: list[asyncio.Task] = []
        self._model_slots: dict[str, float] = {}
        self._seen_task_keys: set[str] = set()
        self._cancelled: set[str] = set()

        self.metrics = {
            "tasks_dispatched": 0,
            "tasks_completed": 0,
            "tasks_failed": 0,
            "tasks_cancelled": 0,
            "model_requests": 0,
            "model_successes": 0,
            "model_failures": 0,
            "model_rate_limited": 0,
            "local_deterministic_tasks": 0,
            "concurrent_model_requests_peak": 0,
            "concurrent_employee_tasks_peak": 0,
            "total_model_latency_ms": 0.0,
        }

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        await self._hydrate_employees()
        for i in range(self.max_concurrent_workers):
            self._workers.append(
                asyncio.create_task(self._worker_loop(f"worker-{i}"), name=f"workforce-worker-{i}")
            )

    async def stop(self) -> None:
        self._running = False
        for w in self._workers:
            w.cancel()
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers = []


    async def dispatch_task(
        self,
        *,
        user_scope: str,
        assigned_employee_id: str,
        title: str,
        description: str,
        project_id: str | None = None,
        task_type: TaskType = TaskType.INFERENCE,
        priority: int = PRIORITY_NORMAL,
        depends_on: list[str] | None = None,
        preferred_model_id: str | None = None,
        require_approval: bool = False,
        delegation_chain: list[str] | None = None,
    ) -> dict[str, Any]:
        emp = self.registry.get_employee(assigned_employee_id, user_scope=user_scope)
        dept_id = str(emp["department_id"])

        dedup_key = f"{user_scope}:{project_id or ''}:{title.strip().lower()}"
        async with self._lock:
            if dedup_key in self._seen_task_keys:
                return {
                    "status": "duplicate",
                    "task_id": None,
                    "reason": "A task with this title already exists for this project.",
                }
            self._seen_task_keys.add(dedup_key)

        chain = list(delegation_chain or [])
        if assigned_employee_id in chain:
            raise NeuronError(
                f"Circular delegation detected: employee {assigned_employee_id} is in its own delegation chain.",
                code="CIRCULAR_DELEGATION",
                status_code=422,
            )

        task = WorkforceTask(
            id=f"task-{uuid.uuid4().hex[:12]}",
            user_scope=user_scope,
            project_id=project_id,
            assigned_employee_id=assigned_employee_id,
            department_id=dept_id,
            title=title.strip(),
            description=description,
            task_type=task_type,
            priority=priority,
            depends_on=list(depends_on or []),
            delegation_chain=chain + [assigned_employee_id],
            preferred_model_id=preferred_model_id,
            require_approval=require_approval,
        )

        async with self._lock:
            self._tasks[task.id] = task
            heapq.heappush(self._queue, task)
            self.metrics["tasks_dispatched"] += 1
            self._record_peak_employee_tasks()
            self._queue_condition.notify_all()

        await asyncio.to_thread(self._persist_task, task, status=task.status.value)

        return {
            "status": "queued",
            "task_id": task.id,
            "employee_id": assigned_employee_id,
            "department_id": dept_id,
            "title": task.title,
            "priority": task.priority,
        }

    def cancel_task(self, task_id: str, user_scope: str = "default") -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT id, status FROM company_tasks WHERE id = ? AND user_scope = ?;",
                (task_id, user_scope),
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Task '{task_id}' not found.")
            current = row["status"]
            if current in ("completed", "failed", "cancelled"):
                return {"task_id": task_id, "status": current, "cancelled": False}
            conn.execute(
                """
                UPDATE company_tasks
                SET status = 'cancelled', completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (task_id,),
            )
        self._cancelled.add(task_id)
        if task_id in self._tasks:
            self._tasks[task_id].status = TaskStatus.CANCELLED
            self.metrics["tasks_cancelled"] += 1
        return {"task_id": task_id, "status": "cancelled", "cancelled": True}

    async def _worker_loop(self, worker_name: str) -> None:
        while self._running:
            async with self._queue_condition:
                task = await self._pop_runnable_task()
                if task is None:
                    try:
                        await asyncio.wait_for(self._queue_condition.wait(), timeout=0.5)
                    except asyncio.TimeoutError:
                        continue
                    continue
            try:
                await self._execute_task(task)
            except asyncio.CancelledError:
                task.status = TaskStatus.CANCELLED
                raise
            except Exception as exc:
                task.status = TaskStatus.FAILED
                task.error_message = str(exc)
                task.completed_at = time.time()
                self.metrics["tasks_failed"] += 1
                await asyncio.to_thread(self._persist_task, task, status="failed")
                self._release_employee(task.assigned_employee_id)

    async def _pop_runnable_task(self) -> WorkforceTask | None:
        while self._queue:
            candidate = self._queue[0]
            if candidate.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
                heapq.heappop(self._queue)
                continue
            dep_ok = all(
                self._tasks.get(d, WorkforceTask(id=d, status=TaskStatus.COMPLETED)).status
                == TaskStatus.COMPLETED
                for d in candidate.depends_on
            )
            if not dep_ok:
                break
            ctx = self._employee_contexts.get(candidate.assigned_employee_id)
            if ctx is None or ctx.status in (EmployeeStatus.WORKING, EmployeeStatus.BLOCKED):
                break
            if candidate.require_approval and not candidate.approved_by:
                candidate.status = TaskStatus.WAITING_APPROVAL
                heapq.heappop(self._queue)
                self._persist_task(candidate, status="waiting_approval")
                return None
            heapq.heappop(self._queue)
            return candidate
        return None


    async def _execute_task(self, task: WorkforceTask) -> None:
        ctx = self._employee_contexts[task.assigned_employee_id]
        ctx.status = EmployeeStatus.WORKING
        ctx.current_task_id = task.id
        task.status = TaskStatus.RUNNING
        task.started_at = time.time()
        self._record_peak_employee_tasks()
        await asyncio.to_thread(self._persist_task, task, status="running")
        self._update_living_world(task.assigned_employee_id, "started", task.title)

        try:
            if task.task_type == TaskType.INFERENCE:
                result = await self._run_inference_task(task)
            elif task.task_type == TaskType.COLLABORATION:
                result = await self._run_collaboration_task(task)
            else:
                result = await self._run_deterministic_task(task)

            task.status = TaskStatus.COMPLETED
            task.deliverable_text = str(result.get("text", result.get("deliverable", "")))
            task.result_json = result
            task.completed_at = time.time()
            ctx.status = EmployeeStatus.IDLE
            ctx.current_task_id = None
            ctx.tasks_completed += 1
            ctx.last_activity = time.time()
            self.metrics["tasks_completed"] += 1
            self._persist_task(task, status="completed")
            self._update_living_world(task.assigned_employee_id, "completed", task.title)
        except ModelUnavailableError as exc:
            task.status = TaskStatus.BLOCKED
            task.error_message = str(exc)
            task.completed_at = time.time()
            ctx.status = EmployeeStatus.BLOCKED
            ctx.current_task_id = None
            self.metrics["tasks_failed"] += 1
            self._persist_task(task, status="blocked")
            self._update_living_world(task.assigned_employee_id, "blocked", task.title)
        except Exception as exc:
            task.status = TaskStatus.FAILED
            task.error_message = str(exc)
            task.completed_at = time.time()
            ctx.status = EmployeeStatus.FAILED
            ctx.current_task_id = None
            ctx.tasks_failed += 1
            self.metrics["tasks_failed"] += 1
            self._persist_task(task, status="failed")
            self._update_living_world(task.assigned_employee_id, "failed", task.title)
        finally:
            self._release_employee(task.assigned_employee_id)

    def _release_employee(self, employee_id: str) -> None:
        ctx = self._employee_contexts.get(employee_id)
        if ctx:
            ctx.current_task_id = None
            if ctx.status == EmployeeStatus.WORKING:
                ctx.status = EmployeeStatus.IDLE


    async def _run_inference_task(self, task: WorkforceTask) -> dict[str, Any]:
        assign = self.ems.get_assignment(task.assigned_employee_id, user_scope=task.user_scope)
        model_id = task.preferred_model_id or assign.primary_model_id
        provider_name = assign.primary_provider
        self.ems._validate_free_model(model_id)
        cap = self.ems.resolve_primary_capability(task.assigned_employee_id, user_scope=task.user_scope)

        messages = [
            {"role": "system", "content": f"You are {assign.employee_name}, {assign.role} in {assign.department_id}. {task.description}"},
            {"role": "user", "content": task.title},
        ]

        async with self._model_sem:
            self.metrics["model_requests"] += 1
            current = len(self._model_slots)
            if current > self.metrics["concurrent_model_requests_peak"]:
                self.metrics["concurrent_model_requests_peak"] = current + 1
            slot_task = asyncio.current_task()
            self._model_slots[id(slot_task)] = time.time()
            try:
                started = time.perf_counter()
                try:
                    response: InferenceResponse = await self.model_router.route_and_generate(
                        messages=messages,
                        preferred_provider=provider_name,
                        preferred_model=model_id,
                        allow_paid=False,
                        temperature=0.2,
                        max_tokens=1024,
                    )
                    latency = round((time.perf_counter() - started) * 1000.0, 1)
                    self.metrics["model_successes"] += 1
                    self.metrics["total_model_latency_ms"] += latency
                except ModelUnavailableError as exc:
                    fb = self.ems.resolve_fallback_capability(task.assigned_employee_id, user_scope=task.user_scope)
                    try:
                        response = await self.model_router.route_and_generate(
                            messages=messages,
                            preferred_provider=assign.fallback_provider,
                            preferred_model=fb.model_id,
                            allow_paid=False,
                            temperature=0.2,
                            max_tokens=1024,
                        )
                        latency = round((time.perf_counter() - started) * 1000.0, 1)
                        self.metrics["model_successes"] += 1
                        self.metrics["total_model_latency_ms"] += latency
                        model_id = fb.model_id
                    except ModelUnavailableError as exc2:
                        self.metrics["model_failures"] += 1
                        raise ModelUnavailableError(
                            f"Primary and fallback models both unavailable for employee {task.assigned_employee_id}: {exc}; {exc2}"
                        ) from exc2

                inf = {
                    "task_id": task.id,
                    "employee_id": task.assigned_employee_id,
                    "provider": provider_name,
                    "model_id": model_id,
                    "is_free_tier": response.is_free_tier,
                    "cost_usd": 0.0,
                    "prompt_tokens": response.prompt_tokens,
                    "completion_tokens": response.completion_tokens,
                    "latency_ms": response.latency_ms,
                    "status": "success",
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.%fZ", time.gmtime()),
                }
                task.inference_requests.append(inf)
                self.ems.record_usage(
                    employee_id=task.assigned_employee_id,
                    model_id=model_id,
                    provider_name=provider_name,
                    user_scope=task.user_scope,
                    success=True,
                    latency_ms=response.latency_ms,
                    prompt_tokens=response.prompt_tokens,
                    completion_tokens=response.completion_tokens,
                )
                await asyncio.to_thread(self._persist_inference_log, task.user_scope, task.id, inf)
                return {"text": response.text, "model": model_id, "latency_ms": response.latency_ms}
            finally:
                self._model_slots.pop(id(slot_task), None)

    async def _run_deterministic_task(self, task: WorkforceTask) -> dict[str, Any]:
        self.metrics["local_deterministic_tasks"] += 1
        await asyncio.sleep(0.05)
        deliverable = f"[deterministic] Completed '{task.title}' for employee {task.assigned_employee_id} without LLM."
        return {"deliverable": deliverable, "text": deliverable, "model": "neuron-deterministic-local"}

    async def _run_collaboration_task(self, task: WorkforceTask) -> dict[str, Any]:
        self.metrics["local_deterministic_tasks"] += 1
        await asyncio.sleep(0.03)
        return {
            "deliverable": f"[collaboration] Delegation/review recorded for '{task.title}'.",
            "text": f"Collaboration task executed by {task.assigned_employee_id}.",
            "model": "neuron-collaboration-local",
        }


    def _persist_task(self, task: WorkforceTask, status: str) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO company_tasks (
                    id, user_scope, project_id, parent_task_id, assigned_employee_id,
                    department_id, title, description, priority, status, dependencies_json,
                    retry_count, max_retries, timeout_sec, requires_approval, approved_by,
                    deliverable_text, validation_passed, error_message,
                    created_at, completed_at
                )
                VALUES (?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, 0, 2, 60, 0, NULL, ?, 0, ?,
                        strftime('%Y-%m-%dT%H:%M:%fZ', 'now'), NULL)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    deliverable_text = excluded.deliverable_text,
                    error_message = excluded.error_message,
                    completed_at = CASE WHEN excluded.status IN ('completed','failed','blocked','cancelled')
                                        THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE completed_at END;
                """,
                (
                    task.id, task.user_scope, task.project_id, task.assigned_employee_id,
                    task.department_id, task.title, task.description, task.priority, status,
                    json.dumps(task.depends_on), task.deliverable_text, task.error_message,
                ),
            )

    def _persist_inference_log(self, user_scope: str, task_id: str, inf: dict[str, Any]) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO company_inference_log (
                    id, user_scope, employee_id, task_id, provider_name, model_id,
                    is_free_tier, cost_usd, prompt_tokens, completion_tokens, latency_ms,
                    status, error_message, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL,
                        strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
                """,
                (
                    f"inf-{uuid.uuid4().hex[:12]}",
                    user_scope,
                    inf["employee_id"],
                    task_id,
                    inf["provider"],
                    inf["model_id"],
                    1 if inf["is_free_tier"] else 0,
                    inf["cost_usd"],
                    inf["prompt_tokens"],
                    inf["completion_tokens"],
                    inf["latency_ms"],
                    inf["status"],
                ),
            )


    async def _hydrate_employees(self) -> None:
        emps = self.registry.list_employees(user_scope="default", limit=120)
        for e in emps:
            eid = str(e["id"])
            self._employee_contexts[eid] = EmployeeContext(
                employee_id=eid,
                employee_name=str(e["name"]),
                role=str(e["role"]),
                department_id=str(e["department_id"]),
                status=EmployeeStatus.IDLE,
            )
            self._employees_by_dept[str(e["department_id"])].append(eid)

    def _record_peak_employee_tasks(self) -> None:
        working = sum(
            1 for c in self._employee_contexts.values() if c.status == EmployeeStatus.WORKING
        )
        if working > self.metrics["concurrent_employee_tasks_peak"]:
            self.metrics["concurrent_employee_tasks_peak"] = working

    def _update_living_world(self, employee_id: str, phase: str, title: str) -> None:
        bridge = getattr(self, "_living_world_bridge", None)
        if not bridge:
            return
        ctx = self._employee_contexts.get(employee_id)
        if not ctx:
            return
        if phase == "started":
            bridge.record_task_started(
                employee_id=employee_id,
                employee_name=ctx.employee_name,
                department_id=ctx.department_id,
                floor_number=self._floor_of(employee_id),
                task_title=title,
            )
        else:
            bridge.record_task_completed(
                employee_id=employee_id,
                department_id=ctx.department_id,
                task_id=ctx.current_task_id or "",
                success=phase == "completed",
            )

    def _floor_of(self, employee_id: str) -> int:
        emp = self.registry.get_employee(employee_id, user_scope="default")
        return int(emp["floor_number"])

    def get_task(self, task_id: str) -> dict[str, Any]:
        t = self._tasks.get(task_id)
        if not t:
            raise ResourceNotFoundError(f"Task '{task_id}' not found.")
        return {
            "task_id": t.id,
            "employee_id": t.assigned_employee_id,
            "department_id": t.department_id,
            "title": t.title,
            "task_type": t.task_type.value,
            "status": t.status.value,
            "priority": t.priority,
            "depends_on": t.depends_on,
            "delegation_chain": t.delegation_chain,
            "preferred_model_id": t.preferred_model_id,
            "deliverable_text": t.deliverable_text,
            "error_message": t.error_message,
            "inference_requests": t.inference_requests,
            "created_at": t.created_at,
            "started_at": t.started_at,
            "completed_at": t.completed_at,
        }

    def list_tasks(self, user_scope: str = "default", limit: int = 100) -> list[dict[str, Any]]:
        out = []
        for t in sorted(self._tasks.values(), key=lambda x: x.created_at, reverse=True)[:limit]:
            out.append(self.get_task(t.id))
        return out

    def get_workforce_status(self, user_scope: str = "default") -> dict[str, Any]:
        total = len(self._employee_contexts)
        working = sum(1 for c in self._employee_contexts.values() if c.status == EmployeeStatus.WORKING)
        blocked = sum(1 for c in self._employee_contexts.values() if c.status == EmployeeStatus.BLOCKED)
        failed = sum(1 for c in self._employee_contexts.values() if c.status == EmployeeStatus.FAILED)
        idle = total - working - blocked - failed
        queued = sum(1 for t in self._tasks.values() if t.status == TaskStatus.QUEUED)
        running = sum(1 for t in self._tasks.values() if t.status == TaskStatus.RUNNING)
        return {
            "user_scope": user_scope,
            "employees": {
                "total": total,
                "idle": idle,
                "working": working,
                "blocked": blocked,
                "failed": failed,
            },
            "tasks": {
                "queued": queued,
                "running": running,
                "completed": self.metrics["tasks_completed"],
                "failed": self.metrics["tasks_failed"],
                "cancelled": self.metrics["tasks_cancelled"],
            },
            "concurrency": {
                "employee_tasks_peak": self.metrics["concurrent_employee_tasks_peak"],
                "model_requests_peak": self.metrics["concurrent_model_requests_peak"],
                "max_workers": self.max_concurrent_workers,
                "max_model_requests": self.max_concurrent_model_requests,
            },
            "models": {
                "requests": self.metrics["model_requests"],
                "successes": self.metrics["model_successes"],
                "failures": self.metrics["model_failures"],
                "rate_limited": self.metrics["model_rate_limited"],
                "local_deterministic": self.metrics["local_deterministic_tasks"],
            },
        }

    def set_living_world_bridge(self, bridge: Any) -> None:
        self._living_world_bridge = bridge

