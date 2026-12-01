# NEURON — Live Activity Event System (Phase 6)

- **EventBus** (`backend/core/events.py`): Bounded in-memory ring buffer (`deque(maxlen=250)`) with monotonic `seq` IDs.
- **Event Schema**: `seq`, `event_id`, `event_type`, `timestamp`, `project_id`, `source_entity`, `target_entity`, `operation_status`, `duration_ms`, `metadata`.
- **Transport**: `WS /api/v1/events/ws?after_seq=N` + `GET /api/v1/events/recent?after_seq=N`. Frontend clients track `lastSeqRef` and automatically reconnect after 3s, replaying any missed events.
