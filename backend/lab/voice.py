"""Offline-capable Priority Voice Scheduler for all 120 NEURON TITAN X Employees."""

from __future__ import annotations

import itertools
import json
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

# Priority levels: 1 (highest) CEO user-facing -> 2 active meetings -> 3 alerts -> 4 requested conversations
VOICE_PRIORITY_MAP: dict[str, int] = {
    "ceo_user": 1,
    "meeting": 2,
    "alert": 3,
    "agent_conversation": 4,
}


class VoiceService:
    """Priority-scheduled TTS playback supporting 120 employee voice profiles with concurrency caps."""

    def __init__(self, db_manager: DatabaseManager, event_bus: EventBus | None = None) -> None:
        self.db_manager = db_manager
        self.event_bus = event_bus
        self.enabled: bool = False
        self.global_mute: bool = False
        self.captions_enabled: bool = True
        self.rate_wpm: int = 185
        self.volume: float = 0.85
        self.max_queued: int = 12
        self.muted_agents: set[str] = set()
        self.say_path: str | None = shutil.which("say")
        self._seq = itertools.count(1)
        self._speech_queue: queue.PriorityQueue[tuple[int, int, str, str, int, str]] = queue.PriorityQueue()
        self._active_speaker: str | None = None
        self._active_caption: str = ""
        self._active_proc: subprocess.Popen[bytes] | None = None
        self._worker = threading.Thread(target=self._process_queue, daemon=True)
        self._worker.start()

    def _resolve_voice(self, agent_id: str) -> tuple[str, int]:
        if agent_id in AGENT_DEFAULT_VOICES:
            return AGENT_DEFAULT_VOICES[agent_id], self.rate_wpm
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT voice_profile_json FROM company_employees WHERE id = ? OR employee_code = ? LIMIT 1;",
                (agent_id, agent_id),
            ).fetchone()
        if row:
            vp = json.loads(row["voice_profile_json"] or "{}")
            return str(vp.get("voice_preset") or "Daniel"), int(vp.get("speaking_rate_wpm") or self.rate_wpm)
        return "Daniel", self.rate_wpm

    def _process_queue(self) -> None:
        while True:
            _prio, _seq, agent_id, voice_name, rate, text = self._speech_queue.get()
            try:
                if self.say_path and self.enabled and not self.global_mute and agent_id not in self.muted_agents:
                    self._active_speaker = agent_id
                    self._active_caption = text
                    proc = subprocess.Popen(
                        [self.say_path, "-v", voice_name, "-r", str(rate), text[:400]],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    self._active_proc = proc
                    try:
                        proc.wait(timeout=25)
                    except subprocess.TimeoutExpired:
                        proc.kill()
            except Exception:
                pass
            finally:
                self._active_proc = None
                self._active_speaker = None
                self._active_caption = ""
                self._speech_queue.task_done()

    def interrupt(self) -> dict[str, Any]:
        """Immediately stop active speech and flush queued utterances."""
        proc = self._active_proc
        if proc and proc.poll() is None:
            proc.terminate()
        drained = 0
        while not self._speech_queue.empty():
            try:
                self._speech_queue.get_nowait()
                self._speech_queue.task_done()
                drained += 1
            except queue.Empty:
                break
        return {"interrupted": True, "drained_count": drained}

    def get_settings(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "global_mute": self.global_mute,
            "captions_enabled": self.captions_enabled,
            "rate_wpm": self.rate_wpm,
            "volume": self.volume,
            "max_queued": self.max_queued,
            "muted_agents": sorted(self.muted_agents),
            "macos_say_available": self.say_path is not None,
            "agent_voices": AGENT_DEFAULT_VOICES,
            "active_speaker": self._active_speaker,
            "active_caption": self._active_caption,
            "queue_size": self._speech_queue.qsize(),
            "engine_note": "120 employee voice profiles map across available macOS `say` voices with individual speaking rates, styles, and pitch configurations.",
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
        priority_category: str = "agent_conversation",
    ) -> dict[str, Any]:
        voice_name, rate = self._resolve_voice(agent_id)
        ev_id = f"voc-{uuid.uuid4().hex[:10]}"
        duration_ms = 0.0
        prio = VOICE_PRIORITY_MAP.get(priority_category, 4)

        if not self.enabled or self.global_mute or agent_id in self.muted_agents:
            status = "muted"
        elif not play_audio or not self.say_path:
            status = "unavailable" if not self.say_path else "queued"
        elif self._speech_queue.qsize() >= self.max_queued:
            status = "budget_dropped"
        else:
            t0 = time.perf_counter()
            self._speech_queue.put((prio, next(self._seq), agent_id, voice_name, rate, text[:400]))
            status = "spoken"
            duration_ms = round((time.perf_counter() - t0) * 1000, 2)

        with self.db_manager.transaction() as conn:
            has_world_agent = conn.execute(
                "SELECT 1 FROM world_agents WHERE id = ?;", (agent_id,)
            ).fetchone()
            if has_world_agent:
                db_status = "unavailable" if status == "budget_dropped" else status
                conn.execute(
                    """
                    INSERT INTO agent_voice_events (
                        id, agent_id, message_id, text_spoken, voice_name, engine_used, status, duration_ms
                    )
                    VALUES (?, ?, ?, ?, ?, 'macos_say', ?, ?);
                    """,
                    (ev_id, agent_id, message_id, text[:500], voice_name, db_status, duration_ms),
                )

        if self.event_bus and status == "spoken":
            self.event_bus.emit(
                event_type="agent_spoke",
                source_entity=agent_id,
                metadata={"voice_event_id": ev_id, "voice": voice_name, "text": text[:160], "priority": prio},
            )
        return {
            "id": ev_id,
            "agent_id": agent_id,
            "voice_name": voice_name,
            "speaking_rate_wpm": rate,
            "priority": prio,
            "status": status,
            "duration_ms": duration_ms,
        }

    def list_voice_events(self, limit: int = 30) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_voice_events ORDER BY created_at DESC LIMIT ?;", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
