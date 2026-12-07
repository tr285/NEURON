"""Secure authentication, scrypt password hashing, session rotation, and Super Admin bootstrap."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from database.connection import DatabaseManager

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")

ACCESS_TTL_MINUTES = 60
REFRESH_TTL_DAYS = 7
VERIFY_TTL_HOURS = 24
RESET_TTL_MINUTES = 30
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


class AuthError(RuntimeError):
    """Typed authentication/authorization error with HTTP status code."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _parse_iso(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def hash_password(password: str) -> str:
    if len(password) < 10:
        raise AuthError("Password must be at least 10 characters.", status_code=422)
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, n_s, r_s, p_s, salt_hex, dk_hex = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AuthService:
    """Manages public registration, login, sessions, verification, reset, and owner bootstrap."""

    def __init__(self, db_manager: DatabaseManager, data_dir: Path) -> None:
        self.db_manager = db_manager
        self.data_dir = data_dir
        self.profiles_root = data_dir / "profiles"
        self.profiles_root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _public_user(row: Any) -> dict[str, Any]:
        return {
            "id": str(row["id"]),
            "email": str(row["email"]),
            "username": str(row["username"]),
            "role": str(row["role"]),
            "status": str(row["status"]),
            "email_verified": bool(row["email_verified"]),
            "created_at": str(row["created_at"]),
            "last_login_at": row["last_login_at"],
        }

    def _validate_identity_inputs(self, email: str, username: str) -> tuple[str, str]:
        clean_email = email.strip().lower()
        clean_user = username.strip()
        if not EMAIL_RE.match(clean_email):
            raise AuthError("Invalid email address.", status_code=422)
        if not USERNAME_RE.match(clean_user):
            raise AuthError("Username must be 3-32 alphanumeric/._- characters.", status_code=422)
        return clean_email, clean_user

    def register_user(self, *, email: str, username: str, password: str) -> dict[str, Any]:
        clean_email, clean_user = self._validate_identity_inputs(email, username)
        pw_hash = hash_password(password)
        user_id = str(uuid.uuid4())
        profile_dir = str((self.profiles_root / user_id).resolve())
        verify_token = secrets.token_urlsafe(32)
        verify_hash = hash_token(verify_token)
        expires_at = _iso(_utcnow() + timedelta(hours=VERIFY_TTL_HOURS))

        with self.db_manager.transaction() as conn:
            dup = conn.execute(
                "SELECT id FROM users WHERE email = ? OR username = ?;",
                (clean_email, clean_user),
            ).fetchone()
            if dup is not None:
                raise AuthError("An account with that email or username already exists.", status_code=409)

            conn.execute(
                """
                INSERT INTO users (id, email, username, password_hash, role, status, email_verified, profile_dir)
                VALUES (?, ?, ?, ?, 'user', 'active', 0, ?);
                """,
                (user_id, clean_email, clean_user, pw_hash, profile_dir),
            )
            conn.execute(
                """
                INSERT INTO auth_tokens (id, user_id, token_type, token_hash, expires_at)
                VALUES (?, ?, 'email_verify', ?, ?);
                """,
                (str(uuid.uuid4()), user_id, verify_hash, expires_at),
            )
            row = conn.execute("SELECT * FROM users WHERE id = ?;", (user_id,)).fetchone()

        Path(profile_dir).mkdir(parents=True, exist_ok=True)
        return {
            "user": self._public_user(row),
            "verification_required": True,
            "verification_token_preview": verify_token,
        }

    def verify_email(self, raw_token: str) -> dict[str, Any]:
        tok_hash = hash_token(raw_token.strip())
        now = _utcnow()
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM auth_tokens WHERE token_hash = ? AND token_type = 'email_verify';",
                (tok_hash,),
            ).fetchone()
            if row is None or row["used_at"] is not None:
                raise AuthError("Invalid or already-used verification token.", status_code=400)
            exp = _parse_iso(row["expires_at"])
            if exp is None or exp < now:
                raise AuthError("Verification token has expired.", status_code=400)
            conn.execute("UPDATE auth_tokens SET used_at = ? WHERE id = ?;", (_iso(now), row["id"]))
            conn.execute(
                "UPDATE users SET email_verified = 1, updated_at = ? WHERE id = ?;",
                (_iso(now), row["user_id"]),
            )
            user_row = conn.execute("SELECT * FROM users WHERE id = ?;", (row["user_id"],)).fetchone()
        return {"verified": True, "user": self._public_user(user_row)}

    def request_password_reset(self, email: str) -> dict[str, Any]:
        clean_email = email.strip().lower()
        now = _utcnow()
        with self.db_manager.transaction() as conn:
            user = conn.execute("SELECT id, status FROM users WHERE email = ?;", (clean_email,)).fetchone()
            if user is None or user["status"] == "deleted":
                return {"accepted": True}
            reset_token = secrets.token_urlsafe(32)
            conn.execute(
                """
                INSERT INTO auth_tokens (id, user_id, token_type, token_hash, expires_at)
                VALUES (?, ?, 'password_reset', ?, ?);
                """,
                (str(uuid.uuid4()), user["id"], hash_token(reset_token), _iso(now + timedelta(minutes=RESET_TTL_MINUTES))),
            )
        return {"accepted": True, "reset_token_preview": reset_token}

    def confirm_password_reset(self, raw_token: str, new_password: str) -> dict[str, Any]:
        pw_hash = hash_password(new_password)
        tok_hash = hash_token(raw_token.strip())
        now = _utcnow()
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM auth_tokens WHERE token_hash = ? AND token_type = 'password_reset';",
                (tok_hash,),
            ).fetchone()
            if row is None or row["used_at"] is not None:
                raise AuthError("Invalid or already-used password reset token.", status_code=400)
            exp = _parse_iso(row["expires_at"])
            if exp is None or exp < now:
                raise AuthError("Password reset token has expired.", status_code=400)
            conn.execute("UPDATE auth_tokens SET used_at = ? WHERE id = ?;", (_iso(now), row["id"]))
            conn.execute(
                "UPDATE users SET password_hash = ?, failed_login_attempts = 0, locked_until = NULL, updated_at = ? WHERE id = ?;",
                (pw_hash, _iso(now), row["user_id"]),
            )
            # Revoke all existing sessions after password reset
            conn.execute(
                "UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL;",
                (_iso(now), row["user_id"]),
            )
        return {"reset": True}

    def login(self, *, email: str, password: str, ip_address: str = "127.0.0.1") -> dict[str, Any]:
        clean_email = email.strip().lower()
        now = _utcnow()
        window_start = _iso(now - timedelta(minutes=5))

        auth_failure: AuthError | None = None
        refreshed: Any = None
        access_token = ""
        refresh_token = ""
        csrf_token = ""
        with self.db_manager.transaction() as conn:
            recent_fails = conn.execute(
                "SELECT COUNT(*) FROM login_attempts WHERE email = ? AND success = 0 AND attempted_at >= ?;",
                (clean_email, window_start),
            ).fetchone()[0]
            if int(recent_fails) >= MAX_FAILED_ATTEMPTS:
                raise AuthError("Too many failed login attempts. Try again later.", status_code=429)

            user = conn.execute("SELECT * FROM users WHERE email = ?;", (clean_email,)).fetchone()
            if user is None or user["status"] == "deleted":
                conn.execute(
                    "INSERT INTO login_attempts (id, email, ip_address, success) VALUES (?, ?, ?, 0);",
                    (str(uuid.uuid4()), clean_email, ip_address),
                )
                auth_failure = AuthError("Invalid email or password.", status_code=401)
            elif user["status"] == "suspended":
                raise AuthError("Account is suspended. Contact the administrator.", status_code=403)
            else:
                locked_until = _parse_iso(user["locked_until"])
                if locked_until is not None and locked_until > now:
                    raise AuthError("Account is temporarily locked due to failed logins.", status_code=429)

                if not verify_password(password, str(user["password_hash"])):
                    fails = int(user["failed_login_attempts"]) + 1
                    lock_ts = _iso(now + timedelta(minutes=LOCKOUT_MINUTES)) if fails >= MAX_FAILED_ATTEMPTS else None
                    conn.execute(
                        "UPDATE users SET failed_login_attempts = ?, locked_until = ?, updated_at = ? WHERE id = ?;",
                        (fails, lock_ts, _iso(now), user["id"]),
                    )
                    conn.execute(
                        "INSERT INTO login_attempts (id, email, ip_address, success) VALUES (?, ?, ?, 0);",
                        (str(uuid.uuid4()), clean_email, ip_address),
                    )
                    auth_failure = AuthError("Invalid email or password.", status_code=401)

            if auth_failure is None:
                access_token = secrets.token_urlsafe(32)
                refresh_token = secrets.token_urlsafe(32)
                csrf_token = secrets.token_urlsafe(24)
                session_id = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO user_sessions (id, user_id, access_token_hash, refresh_token_hash, csrf_token, expires_at, refresh_expires_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        session_id,
                        user["id"],
                        hash_token(access_token),
                        hash_token(refresh_token),
                        csrf_token,
                        _iso(now + timedelta(minutes=ACCESS_TTL_MINUTES)),
                        _iso(now + timedelta(days=REFRESH_TTL_DAYS)),
                    ),
                )
                conn.execute(
                    "UPDATE users SET failed_login_attempts = 0, locked_until = NULL, last_login_at = ?, updated_at = ? WHERE id = ?;",
                    (_iso(now), _iso(now), user["id"]),
                )
                conn.execute(
                    "INSERT INTO login_attempts (id, email, ip_address, success) VALUES (?, ?, ?, 1);",
                    (str(uuid.uuid4()), clean_email, ip_address),
                )
                refreshed = conn.execute("SELECT * FROM users WHERE id = ?;", (user["id"],)).fetchone()
        if auth_failure is not None:
            raise auth_failure
        if refreshed is None:
            raise AuthError("Invalid email or password.", status_code=401)

        return {
            "user": self._public_user(refreshed),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "csrf_token": csrf_token,
            "expires_in": ACCESS_TTL_MINUTES * 60,
        }

    def authenticate_token(self, access_token: str) -> dict[str, Any]:
        tok_hash = hash_token(access_token.strip())
        now = _utcnow()
        with self.db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT s.id AS session_id, s.expires_at, s.revoked_at, s.csrf_token, u.*
                FROM user_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.access_token_hash = ?;
                """,
                (tok_hash,),
            ).fetchone()
        if row is None or row["revoked_at"] is not None:
            raise AuthError("Invalid or revoked session.", status_code=401)
        exp = _parse_iso(row["expires_at"])
        if exp is None or exp < now:
            raise AuthError("Session expired.", status_code=401)
        if row["status"] != "active":
            raise AuthError("Account is not active.", status_code=403)
        user = self._public_user(row)
        user["session_id"] = str(row["session_id"])
        user["csrf_token"] = str(row["csrf_token"])
        user["profile_dir"] = str(row["profile_dir"])
        return user

    def refresh_session(self, refresh_token: str) -> dict[str, Any]:
        ref_hash = hash_token(refresh_token.strip())
        now = _utcnow()
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                """
                SELECT s.*, u.status, u.role, u.email, u.username, u.email_verified, u.created_at, u.last_login_at
                FROM user_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.refresh_token_hash = ?;
                """,
                (ref_hash,),
            ).fetchone()
            if row is None or row["revoked_at"] is not None:
                raise AuthError("Invalid or revoked refresh token.", status_code=401)
            exp = _parse_iso(row["refresh_expires_at"])
            if exp is None or exp < now:
                raise AuthError("Refresh token expired.", status_code=401)
            if row["status"] != "active":
                raise AuthError("Account is not active.", status_code=403)

            conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE id = ?;", (_iso(now), row["id"]))
            new_access = secrets.token_urlsafe(32)
            new_refresh = secrets.token_urlsafe(32)
            new_csrf = secrets.token_urlsafe(24)
            conn.execute(
                """
                INSERT INTO user_sessions (id, user_id, access_token_hash, refresh_token_hash, csrf_token, expires_at, refresh_expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    row["user_id"],
                    hash_token(new_access),
                    hash_token(new_refresh),
                    new_csrf,
                    _iso(now + timedelta(minutes=ACCESS_TTL_MINUTES)),
                    _iso(now + timedelta(days=REFRESH_TTL_DAYS)),
                ),
            )
        return {
            "user": self._public_user(row),
            "access_token": new_access,
            "refresh_token": new_refresh,
            "csrf_token": new_csrf,
            "expires_in": ACCESS_TTL_MINUTES * 60,
        }

    def logout(self, access_token: str) -> None:
        tok_hash = hash_token(access_token.strip())
        with self.db_manager.transaction() as conn:
            conn.execute(
                "UPDATE user_sessions SET revoked_at = ? WHERE access_token_hash = ? AND revoked_at IS NULL;",
                (_iso(_utcnow()), tok_hash),
            )

    def get_bootstrap_status(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT initialized, initialized_at FROM owner_bootstrap_state WHERE id = 1;").fetchone()
            return {
                "owner_initialized": bool(row and row["initialized"]),
                "initialized_at": row["initialized_at"] if row else None,
            }

    def ensure_owner_setup_token(self) -> str | None:
        """Generate a one-time setup token if owner is not yet initialized."""
        with self.db_manager.transaction() as conn:
            row = conn.execute("SELECT * FROM owner_bootstrap_state WHERE id = 1;").fetchone()
            if row and row["initialized"]:
                return None
            env_tok = os.environ.get("NEURON_OWNER_SETUP_TOKEN", "").strip()
            raw_tok = env_tok or secrets.token_urlsafe(32)
            conn.execute(
                "UPDATE owner_bootstrap_state SET setup_token_hash = ? WHERE id = 1;",
                (hash_token(raw_tok),),
            )
        token_file = self.data_dir / "owner_setup_token.txt"
        if not env_tok:
            token_file.write_text(raw_tok, encoding="utf-8")
            os.chmod(token_file, 0o600)
        return raw_tok

    def claim_owner_account(
        self,
        *,
        setup_token: str,
        email: str,
        username: str,
        password: str,
    ) -> dict[str, Any]:
        clean_email, clean_user = self._validate_identity_inputs(email, username)
        pw_hash = hash_password(password)
        user_id = str(uuid.uuid4())
        profile_dir = str((self.profiles_root / user_id).resolve())
        now_iso = _iso(_utcnow())

        with self.db_manager.transaction() as conn:
            state = conn.execute("SELECT * FROM owner_bootstrap_state WHERE id = 1;").fetchone()
            if state is None or state["initialized"]:
                raise AuthError("Super Admin owner is already initialized.", status_code=409)
            expected_hash = str(state["setup_token_hash"] or "")
            if not expected_hash or not hmac.compare_digest(hash_token(setup_token.strip()), expected_hash):
                raise AuthError("Invalid one-time Super Admin setup token.", status_code=403)

            dup = conn.execute(
                "SELECT id FROM users WHERE email = ? OR username = ?;",
                (clean_email, clean_user),
            ).fetchone()
            if dup is not None:
                raise AuthError("Email or username already exists.", status_code=409)

            conn.execute(
                """
                INSERT INTO users (id, email, username, password_hash, role, status, email_verified, profile_dir)
                VALUES (?, ?, ?, ?, 'owner', 'active', 1, ?);
                """,
                (user_id, clean_email, clean_user, pw_hash, profile_dir),
            )
            conn.execute(
                """
                UPDATE owner_bootstrap_state
                SET initialized = 1, owner_user_id = ?, setup_token_hash = NULL, initialized_at = ?
                WHERE id = 1;
                """,
                (user_id, now_iso),
            )
            conn.execute(
                """
                INSERT INTO admin_audit_log (id, actor_user_id, action, target_user_id, details_json)
                VALUES (?, ?, 'owner_bootstrap_claimed', ?, ?);
                """,
                (str(uuid.uuid4()), user_id, user_id, json.dumps({"email": clean_email})),
            )
            row = conn.execute("SELECT * FROM users WHERE id = ?;", (user_id,)).fetchone()

        Path(profile_dir).mkdir(parents=True, exist_ok=True)
        (self.data_dir / "owner_setup_token.txt").unlink(missing_ok=True)
        return {"owner": self._public_user(row)}


class AdminService:
    """Super Admin & Admin user governance with strict owner-protection invariants."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def _audit(self, conn: Any, actor_id: str, action: str, target_id: str | None, details: dict[str, Any]) -> None:
        conn.execute(
            """
            INSERT INTO admin_audit_log (id, actor_user_id, action, target_user_id, details_json)
            VALUES (?, ?, ?, ?, ?);
            """,
            (str(uuid.uuid4()), actor_id, action, target_id, json.dumps(details)),
        )

    def list_users(self, query: str | None = None) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if query:
                like = f"%{query.strip()}%"
                rows = conn.execute(
                    "SELECT * FROM users WHERE email LIKE ? OR username LIKE ? ORDER BY created_at DESC;",
                    (like, like),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC;").fetchall()
        return [AuthService._public_user(r) for r in rows]

    def set_user_status(self, *, actor: dict[str, Any], target_user_id: str, new_status: str) -> dict[str, Any]:
        if new_status not in ("active", "suspended"):
            raise AuthError("Invalid target status.", status_code=422)
        with self.db_manager.transaction() as conn:
            target = conn.execute("SELECT * FROM users WHERE id = ?;", (target_user_id,)).fetchone()
            if target is None:
                raise AuthError("User not found.", status_code=404)
            if target["role"] == "owner":
                raise AuthError("Owner account cannot be suspended or modified by admins.", status_code=403)
            conn.execute(
                "UPDATE users SET status = ?, updated_at = ? WHERE id = ?;",
                (new_status, _iso(_utcnow()), target_user_id),
            )
            if new_status == "suspended":
                conn.execute(
                    "UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL;",
                    (_iso(_utcnow()), target_user_id),
                )
            self._audit(conn, actor["id"], f"user_status_{new_status}", target_user_id, {"status": new_status})
            updated = conn.execute("SELECT * FROM users WHERE id = ?;", (target_user_id,)).fetchone()
        return AuthService._public_user(updated)

    def assign_role(self, *, actor: dict[str, Any], target_user_id: str, role: str) -> dict[str, Any]:
        if role not in ("admin", "user"):
            raise AuthError("Only 'admin' or 'user' roles may be assigned.", status_code=422)
        if actor["role"] != "owner":
            raise AuthError("Only the permanent Super Admin owner may assign admin roles.", status_code=403)
        with self.db_manager.transaction() as conn:
            target = conn.execute("SELECT * FROM users WHERE id = ?;", (target_user_id,)).fetchone()
            if target is None:
                raise AuthError("User not found.", status_code=404)
            if target["role"] == "owner":
                raise AuthError("Owner role is permanent and cannot be demoted.", status_code=403)
            conn.execute(
                "UPDATE users SET role = ?, updated_at = ? WHERE id = ?;",
                (role, _iso(_utcnow()), target_user_id),
            )
            self._audit(conn, actor["id"], "user_role_assigned", target_user_id, {"role": role})
            updated = conn.execute("SELECT * FROM users WHERE id = ?;", (target_user_id,)).fetchone()
        return AuthService._public_user(updated)

    def delete_user(self, *, actor: dict[str, Any], target_user_id: str, confirm: bool) -> dict[str, Any]:
        if not confirm:
            raise AuthError("Explicit confirmation is required to delete an account.", status_code=422)
        with self.db_manager.transaction() as conn:
            target = conn.execute("SELECT * FROM users WHERE id = ?;", (target_user_id,)).fetchone()
            if target is None:
                raise AuthError("User not found.", status_code=404)
            if target["role"] == "owner":
                raise AuthError("Permanent Super Admin owner cannot be deleted.", status_code=403)
            if actor["role"] != "owner" and target["role"] == "admin":
                raise AuthError("Only owner may delete an admin account.", status_code=403)
            now_iso = _iso(_utcnow())
            conn.execute(
                "UPDATE users SET status = 'deleted', updated_at = ? WHERE id = ?;",
                (now_iso, target_user_id),
            )
            conn.execute(
                "UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL;",
                (now_iso, target_user_id),
            )
            self._audit(conn, actor["id"], "user_deleted", target_user_id, {"retention": "soft_deleted"})
        return {"deleted": True, "user_id": target_user_id}

    def get_stats(self) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            total = conn.execute("SELECT COUNT(*) FROM users;").fetchone()[0]
            active = conn.execute("SELECT COUNT(*) FROM users WHERE status = 'active';").fetchone()[0]
            suspended = conn.execute("SELECT COUNT(*) FROM users WHERE status = 'suspended';").fetchone()[0]
            verified = conn.execute("SELECT COUNT(*) FROM users WHERE email_verified = 1;").fetchone()[0]
        return {
            "total_users": int(total),
            "active_users": int(active),
            "suspended_users": int(suspended),
            "verified_users": int(verified),
        }

    def list_audit_logs(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM admin_audit_log ORDER BY created_at DESC LIMIT ?;",
                (max(1, min(limit, 500)),),
            ).fetchall()
        return [dict(r) for r in rows]
