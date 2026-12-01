"""Unified Live Activity EventBus with bounded history and WebSocket broadcast."""

from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid

from fastapi import WebSocket


@dataclass(frozen=True)
class LiveEvent:
    """Structured real-time event emitted by NEURON backend operations."""

    seq: int
    event_id: str
    event_type: str
    timestamp: str
    project_id: str | None = None
    source_entity: str | None = None
    target_entity: str | None = None
    operation_status: str = "completed"
    duration_ms: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "timestamp": self.timestamp,
            "project_id": self.project_id,
            "source_entity": self.source_entity,
            "target_entity": self.target_entity,
            "operation_status": self.operation_status,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }


class EventBus:
    """Bounded in-memory event bus supporting WebSocket subscribers and replay."""

    def __init__(self, max_events: int = 250) -> None:
        self._buffer: deque[LiveEvent] = deque(maxlen=max_events)
        self._seq = 0
        self._subscribers: set[WebSocket] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def emit(
        self,
        event_type: str,
        project_id: str | None = None,
        source_entity: str | None = None,
        target_entity: str | None = None,
        operation_status: str = "completed",
        duration_ms: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> LiveEvent:
        self._seq += 1
        ev = LiveEvent(
            seq=self._seq,
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            timestamp=datetime.now(timezone.utc).isoformat(),
            project_id=project_id,
            source_entity=source_entity,
            target_entity=target_entity,
            operation_status=operation_status,
            duration_ms=duration_ms,
            metadata=metadata or {},
        )
        self._buffer.append(ev)
        if self._loop and self._loop.is_running() and self._subscribers:
            payload = ev.to_dict()
            asyncio.run_coroutine_threadsafe(self._broadcast(payload), self._loop)
        return ev

    async def _broadcast(self, payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._subscribers):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._subscribers.discard(ws)

    def get_recent(self, after_seq: int = 0, limit: int = 100) -> list[dict[str, Any]]:
        items = [e.to_dict() for e in self._buffer if e.seq > after_seq]
        return items[-limit:]

    async def connect(self, ws: WebSocket, after_seq: int = 0) -> None:
        await ws.accept()
        self._subscribers.add(ws)
        for item in self.get_recent(after_seq=after_seq, limit=50):
            await ws.send_json(item)

    def disconnect(self, ws: WebSocket) -> None:
        self._subscribers.discard(ws)
