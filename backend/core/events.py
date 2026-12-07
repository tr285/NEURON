"""Unified Live Activity EventBus with bounded history and WebSocket broadcast.

Security Model:
- Events have explicit visibility: PRIVATE, USER, TENANT, GLOBAL
- PRIVATE: Only the emitting user (user_scope must match emitting user exactly)
- USER: Specific user via user_scope (explicitly set by emitter)
- TENANT: All users in same tenant/company (requires tenant_id on event and subscriber)
- GLOBAL: Explicitly approved public events (requires explicit GLOBAL visibility)
- Default is PRIVATE (fail-closed)
- Missing visibility does NOT become public - fails closed
"""

from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from fastapi import WebSocket


class EventVisibility(Enum):
    """Event visibility levels - explicit classification required.
    
    PRIVATE: Visible only to the emitting user. Requires user_scope to match exactly.
    USER: Visible to specific user via user_scope. Set explicitly by emitter.
    TENANT: Visible to all users in same tenant/company. Requires tenant_id on event and subscriber.
    GLOBAL: Explicitly approved public events. Must be explicitly set by trusted code.
    """
    PRIVATE = "private"      # Visible only to the emitting user (default, fail-closed)
    USER = "user"            # Visible to specific user (user_scope required)
    TENANT = "tenant"        # Visible to all users in the same tenant/company
    GLOBAL = "global"        # Explicitly approved public events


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
    visibility: EventVisibility = EventVisibility.PRIVATE  # Default: PRIVATE (fail-closed)
    user_scope: str | None = None  # User scope for USER visibility
    tenant_id: str | None = None   # Tenant/company ID for TENANT visibility
    emitting_user_id: str | None = None  # User who emitted the event (for PRIVATE verification)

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
            "visibility": self.visibility.value,
            "user_scope": self.user_scope,
            "tenant_id": self.tenant_id,
            "emitting_user_id": self.emitting_user_id,
        }


class EventBus:
    """Bounded in-memory event bus supporting WebSocket subscribers, user-scope filtering, and replay.
    
    Security Model:
    - Subscribers have user_id and tenant_id (from authenticated session)
    - Events have visibility level and associated scope identifiers
    - Visibility is checked on both emit (broadcast) and replay (get_recent)
    - Default is PRIVATE (fail-closed) - missing visibility does NOT become public
    - TENANT visibility requires both event and subscriber to have matching tenant_id
    - GLOBAL visibility must be explicitly set by trusted backend code
    """

    def __init__(self, max_events: int = 250) -> None:
        self._buffer: deque[LiveEvent] = deque(maxlen=max_events)
        self._seq = 0
        # subscribers: WebSocket -> (user_id, tenant_id)
        self._subscribers: dict[WebSocket, tuple[str | None, str | None]] = {}
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @staticmethod
    def _is_visible_to(
        ev: LiveEvent,
        subscriber_user_id: str | None,
        subscriber_tenant_id: str | None,
    ) -> bool:
        """Check if an event is visible to a subscriber.
        
        Returns False by default (fail-closed) for any unknown/missing visibility.
        """
        # GLOBAL events are visible to all authenticated subscribers
        if ev.visibility == EventVisibility.GLOBAL:
            return subscriber_user_id is not None
        
        # PRIVATE: Only visible to the emitting user
        if ev.visibility == EventVisibility.PRIVATE:
            if ev.emitting_user_id is None:
                return False  # Fail closed - no emitting user recorded
            return subscriber_user_id == ev.emitting_user_id
        
        # USER: Visible to specific user via user_scope
        if ev.visibility == EventVisibility.USER:
            if ev.user_scope is None:
                return False  # Fail closed - USER visibility requires user_scope
            return subscriber_user_id == ev.user_scope
        
        # TENANT: Visible to all users in same tenant/company
        if ev.visibility == EventVisibility.TENANT:
            if ev.tenant_id is None:
                return False  # Fail closed - TENANT visibility requires tenant_id
            if subscriber_tenant_id is None:
                return False  # Subscriber has no tenant - cannot see tenant events
            return subscriber_tenant_id == ev.tenant_id
        
        # Unknown visibility - fail closed
        return False

    def emit(
        self,
        event_type: str,
        project_id: str | None = None,
        source_entity: str | None = None,
        target_entity: str | None = None,
        operation_status: str = "completed",
        duration_ms: float | None = None,
        metadata: dict[str, Any] | None = None,
        visibility: EventVisibility = EventVisibility.PRIVATE,
        user_scope: str | None = None,
        tenant_id: str | None = None,
        emitting_user_id: str | None = None,
    ) -> LiveEvent:
        """Emit an event with explicit visibility and scope.
        
        Args:
            event_type: Type of event
            project_id: Optional project ID
            source_entity: Optional source entity
            target_entity: Optional target entity
            operation_status: Operation status
            duration_ms: Optional duration
            metadata: Optional metadata
            visibility: Event visibility level (default PRIVATE - fail-closed)
            user_scope: User ID for USER visibility (required for USER visibility)
            tenant_id: Tenant/company ID for TENANT visibility (required for TENANT visibility)
            emitting_user_id: User who emitted the event (required for PRIVATE visibility)
        """
        # Validate visibility requirements (internal local service calls default PRIVATE to user_scope or "local")
        if visibility == EventVisibility.USER and user_scope is None:
            raise ValueError("USER visibility requires user_scope")
        if visibility == EventVisibility.TENANT and tenant_id is None:
            raise ValueError("TENANT visibility requires tenant_id")
        resolved_emitting_user_id = emitting_user_id
        if visibility == EventVisibility.PRIVATE and resolved_emitting_user_id is None:
            resolved_emitting_user_id = user_scope or "local"
        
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
            visibility=visibility,
            user_scope=user_scope,
            tenant_id=tenant_id,
            emitting_user_id=resolved_emitting_user_id,
        )
        self._buffer.append(ev)
        if self._loop and self._loop.is_running() and self._subscribers:
            asyncio.run_coroutine_threadsafe(self._broadcast(ev), self._loop)
        return ev

    async def _broadcast(self, ev: LiveEvent) -> None:
        payload = ev.to_dict()
        dead: list[WebSocket] = []
        for ws, (sub_user_id, sub_tenant_id) in list(self._subscribers.items()):
            if not self._is_visible_to(ev, sub_user_id, sub_tenant_id):
                continue
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._subscribers.pop(ws, None)

    def get_recent(
        self,
        after_seq: int = 0,
        limit: int = 100,
        user_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get recent events visible to the given user/tenant scope."""
        items = [
            e.to_dict()
            for e in self._buffer
            if e.seq > after_seq and self._is_visible_to(e, user_id, tenant_id)
        ]
        return items[-limit:]

    async def connect(
        self,
        ws: WebSocket,
        after_seq: int = 0,
        user_id: str | None = None,
        tenant_id: str | None = None,
    ) -> None:
        """Connect a WebSocket subscriber with user and tenant identity.
        
        Args:
            ws: WebSocket connection
            after_seq: Sequence number to replay from
            user_id: Authenticated user ID (None for unauthenticated/local)
            tenant_id: Tenant/company ID (None if not applicable)
        """
        await ws.accept()
        self._subscribers[ws] = (user_id, tenant_id)
        for item in self.get_recent(after_seq=after_seq, limit=50, user_id=user_id, tenant_id=tenant_id):
            await ws.send_json(item)

    def disconnect(self, ws: WebSocket) -> None:
        """Disconnect a WebSocket subscriber."""
        self._subscribers.pop(ws, None)
