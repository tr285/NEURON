"""Per-user isolated SQLite profile, files, Keychain, and automation state."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from backend.auth.service import AuthError
from backend.memory.service import MemoryEngine
from backend.security.keychain import MacOSKeychainStore
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


class UserProfileContext:
    """Isolated runtime context for a single authenticated user account."""

    def __init__(self, user: dict[str, Any], migrations_dir: Path) -> None:
        self.user_id = str(user["id"])
        self.profile_dir = Path(str(user["profile_dir"])).resolve()
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self.files_dir = (self.profile_dir / "files").resolve()
        self.files_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.profile_dir / "neuron_profile.db"
        self.db_manager = DatabaseManager(self.db_path)
        MigrationRunner(self.db_manager, migrations_dir).apply_pending()
        self.memory_engine = MemoryEngine(self.db_manager)
        self.keychain = MacOSKeychainStore()
        self.keychain.SERVICE_PREFIX = f"ai.neuron.user.{self.user_id}.provider"

    def resolve_safe_file_path(self, rel_path: str) -> Path:
        if not rel_path or "\x00" in rel_path:
            raise AuthError("Invalid file path.", status_code=400)
        candidate = (self.files_dir / rel_path).resolve()
        if not candidate.is_relative_to(self.files_dir) or candidate == self.files_dir:
            raise AuthError("Path traversal outside user profile directory is forbidden.", status_code=403)
        return candidate

    def write_file(self, rel_path: str, content: str) -> dict[str, Any]:
        target = self.resolve_safe_file_path(rel_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return {"path": str(target.relative_to(self.files_dir)), "bytes": len(content.encode("utf-8"))}

    def read_file(self, rel_path: str) -> dict[str, Any]:
        target = self.resolve_safe_file_path(rel_path)
        if not target.is_file():
            raise AuthError("File not found in your profile.", status_code=404)
        return {"path": str(target.relative_to(self.files_dir)), "content": target.read_text(encoding="utf-8")}

    def list_files(self) -> list[str]:
        return sorted(
            str(p.relative_to(self.files_dir))
            for p in self.files_dir.rglob("*")
            if p.is_file()
        )

    def add_conversation_message(self, role: str, content: str) -> dict[str, Any]:
        msg_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO activity_events (id, event_type, actor, summary, payload_json)
                VALUES (?, 'user_conversation', ?, ?, ?);
                """,
                (msg_id, role, content[:160], json.dumps({"role": role, "content": content})),
            )
        return {"id": msg_id, "role": role, "content": content}

    def list_conversations(self) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT id, payload_json, created_at FROM activity_events WHERE event_type = 'user_conversation' ORDER BY created_at DESC LIMIT 100;"
            ).fetchall()
        out = []
        for r in rows:
            p = json.loads(str(r["payload_json"]))
            out.append({"id": r["id"], "role": p.get("role"), "content": p.get("content"), "created_at": r["created_at"]})
        return out

    def create_automation(self, name: str, command: str) -> dict[str, Any]:
        auto_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO activity_events (id, event_type, actor, summary, payload_json)
                VALUES (?, 'user_automation', 'user', ?, ?);
                """,
                (auto_id, name, json.dumps({"name": name, "command": command, "enabled": True})),
            )
        return {"id": auto_id, "name": name, "command": command, "enabled": True}

    def list_automations(self) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT id, payload_json, created_at FROM activity_events WHERE event_type = 'user_automation' ORDER BY created_at DESC;"
            ).fetchall()
        out = []
        for r in rows:
            p = json.loads(str(r["payload_json"]))
            out.append({"id": r["id"], **p, "created_at": r["created_at"]})
        return out

    def get_automation(self, auto_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT id, payload_json, created_at FROM activity_events WHERE id = ? AND event_type = 'user_automation';",
                (auto_id,),
            ).fetchone()
        if row is None:
            raise AuthError("Automation not found in your profile.", status_code=404)
        return {"id": row["id"], **json.loads(str(row["payload_json"])), "created_at": row["created_at"]}
