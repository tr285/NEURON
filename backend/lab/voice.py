"""Lightweight offline-capable Voice Layer using macOS native `say` and Web Speech fallback."""

from __future__ import annotations

import queue
import shutil
import subprocess
import threading
import time
import uuid
from typing import Any

from backend.core.events import EventBus
from database.connection import DatabaseManager

AGENT_DEFAULT_VOICES: dict[str, str] = {
    "agent-orion": "Daniel",
    "agent-atlas": "Oliver",
    "agent-nova": "Alex",
    "agent-echo": "Samantha",
    "agent-sage": "Karen",
    "agent-aegis": "Fred",
    "emp-tukaram": "Daniel",
    "emp-yash": "Alex",
    "emp-vaishu": "Samantha",
    "emp-shrushti": "Karen",
    "emp-harshal": "Oliver",
}


class VoiceService:
    """Manages optional agent TTS playback with turn-taking speech queue and per-agent controls."""

    def __init__(self, db_manager: DatabaseManager, event_bus: EventBus | None = None) -> None:
        self.db_manager = db_manager
        self.event_bus = event_bus
        self.enabled: bool = False
        self.global_mute: bool = False
        self.captions_enabled: bool = True
        self.rate_wpm: int = 185
        self.volume: float = 0.85
        self.muted_agents: set[str] = set()
        self.say_path: str | None = shutil.which("say")
        self._speech_queue: queue.Queue[tuple[str, str, str]] = queue.Queue()
        self._active_speaker: str | None = None
        self._active_caption: str = ""
        self._worker = threading.Thread(target=self._process_queue, daemon=True)
        self._worker.start()

    def _process_queue(self) -> None:
        while True:
            agent_id, voice_name, text = self._speech_queue.get()
            try:
                if self.say_path and self.enabled and not self.global_mute and agent_id not in self.muted_agents:
                    self._active_speaker = agent_id
                    self._active_caption = text
                    subprocess.run(
                        [self.say_path, "-v", voice_name, "-r", str(self.rate_wpm), text[:400]],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=25,
                        check=False,
                    )
            except Exception:
                pass
            finally:
                self._active_speaker = None
                self._active_caption = ""
                self._speech_queue.task_done()

    def get_settings(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "global_mute": self.global_mute,
            "captions_enabled": self.captions_enabled,
            "rate_wpm": self.rate_wpm,
            "volume": self.volume,
            "muted_agents": sorted(self.muted_agents),
            "macos_say_available": self.say_path is not None,
            "agent_voices": AGENT_DEFAULT_VOICES,
            "active_speaker": self._active_speaker,
            "active_caption": self._active_caption,
            "queue_size": self._speech_queue.qsize(),
        }

    def update_settings(
        self,
        enabled: bool | None = None,
        rate_wpm: int | None = None,
        mute_agent_id: str | None = None,
        muted: bool | None = None,
        global_mute: bool | None = None,
        captions_enabled: bool | None = None,
        volume: float | None = None,
    ) -> dict[str, Any]:
        if enabled is not None:
            self.enabled = bool(enabled)
        if global_mute is not None:
            self.global_mute = bool(global_mute)
        if captions_enabled is not None:
            self.captions_enabled = bool(captions_enabled)
        if rate_wpm is not None:
            self.rate_wpm = max(110, min(300, int(rate_wpm)))
        if volume is not None:
            self.volume = max(0.0, min(1.0, float(volume)))
        if mute_agent_id is not None and muted is not None:
            if muted:
                self.muted_agents.add(mute_agent_id)
            else:
                self.muted_agents.discard(mute_agent_id)
        return self.get_settings()

    def speak_agent_message(
        self,
        agent_id: str,
        text: str,
        message_id: str | None = None,
        play_audio: bool = True,
    ) -> dict[str, Any]:
        voice_name = AGENT_DEFAULT_VOICES.get(agent_id, "Daniel")
        ev_id = f"voc-{uuid.uuid4().hex[:10]}"
        duration_ms = 0.0

        if not self.enabled or self.global_mute or agent_id in self.muted_agents:
            status = "muted"
        elif not play_audio or not self.say_path:
            status = "unavailable" if not self.say_path else "queued"
        else:
            t0 = time.perf_counter()
            self._speech_queue.put((agent_id, voice_name, text[:400]))
            status = "spoken"
            duration_ms = round((time.perf_counter() - t0) * 1000, 2)

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_voice_events (
                    id, agent_id, message_id, text_spoken, voice_name, engine_used, status, duration_ms
                )
                VALUES (?, ?, ?, ?, ?, 'macos_say', ?, ?);
                """,
                (ev_id, agent_id, message_id, text[:500], voice_name, status, duration_ms),
            )

        if self.event_bus and status == "spoken":
            self.event_bus.emit(
                event_type="agent_spoke",
                source_entity=agent_id,
                metadata={"voice_event_id": ev_id, "voice": voice_name, "text": text[:160]},
            )
        return {
            "id": ev_id,
            "agent_id": agent_id,
            "voice_name": voice_name,
            "status": status,
            "duration_ms": duration_ms,
        }

    def list_voice_events(self, limit: int = 30) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_voice_events ORDER BY created_at DESC LIMIT ?;", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
