"""Security tests for EventBus event visibility and authorization."""

import pytest
from backend.core.events import EventBus, EventVisibility, LiveEvent


class TestEventBusSecurity:
    """Tests for EventBus security model - fail-closed visibility."""

    def test_private_event_only_visible_to_emitting_user(self):
        """PRIVATE events are only visible to the emitting user."""
        bus = EventBus(max_events=100)
        
        # Emit a PRIVATE event from user-a
        bus.emit(
            event_type="test_event",
            visibility=EventVisibility.PRIVATE,
            emitting_user_id="user-a",
        )
        
        # user-a should see it
        events_a = bus.get_recent(user_id="user-a")
        assert len(events_a) == 1
        assert events_a[0]["event_type"] == "test_event"
        
        # user-b should NOT see it
        events_b = bus.get_recent(user_id="user-b")
        assert len(events_b) == 0
        
        # unauthenticated (None) should NOT see it
        events_none = bus.get_recent(user_id=None)
        assert len(events_none) == 0

    def test_user_event_visible_to_specified_user(self):
        """USER events are visible to the specified user_scope."""
        bus = EventBus(max_events=100)
        
        # Emit a USER event for user-b
        bus.emit(
            event_type="user_event",
            visibility=EventVisibility.USER,
            user_scope="user-b",
        )
        
        # user-b should see it
        events_b = bus.get_recent(user_id="user-b")
        assert len(events_b) == 1
        
        # user-a should NOT see it
        events_a = bus.get_recent(user_id="user-a")
        assert len(events_a) == 0