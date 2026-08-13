"""File-based light auth — users under DEER_FLOW_HOME/users_store.json."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from deerflow.persistence.paths import DEFAULT_USER_ID, get_deer_flow_home

_lock = threading.RLock()

ACCESS_COOKIE = "access_token"
CSRF_COOKIE = "csrf_token"
TOKEN_TTL_SECONDS = 60 * 60 * 24 * 14  # 14 days


def users_store_path() -> Path:
    return get_deer_flow_home() / "users_store.json"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_store() -> dict[str, Any]:
    path = users_store_path()
    if not path.exists():
        return {"users": {}, "sessions": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"users": {}, "sessions": {}}
    if not isinstance(data, dict):
        return {"users": {}, "sessions": {}}
    data.setdefault("users", {})
    data.setdefault("sessions", {})
    return data


def _write_store(data: dict[str, Any]) -> None:
    path = users_store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return salt, digest.hex()


def _verify_password(password: str, salt: str, password_hash: str) -> bool:
    _, digest = _hash_password(password, salt)
    return hmac.compare_digest(digest, password_hash)


def auth_bypass_enabled() -> bool:
    """If no users exist, allow local single-user bypass (configurable)."""
    raw = os.environ.get("DEER_FLOW_AUTH_BYPASS", "1").strip().lower()
    if raw in ("0", "false", "no", "off"):
        return False
    return True


def user_count() -> int:
    with _lock:
        return len((_read_store().get("users") or {}))


def has_users() -> bool:
    return user_count() > 0


@dataclass
class AuthUser:
    user_id: str
    username: str
    created_at: str


def register_user(username: str, password: str) -> AuthUser:
    username = username.strip()
    if not username or not password:
        raise ValueError("username and password are required")
    if len(password) < 4:
        raise ValueError("password must be at least 4 characters")
    with _lock:
        store = _read_store()
        users = store.get("users") or {}
        for uid, entry in users.items():
            if str(entry.get("username") or "").lower() == username.lower():
                raise ValueError("username already exists")
        user_id = username.lower().replace(" ", "_")
        # avoid colliding with reserved local
        if user_id == DEFAULT_USER_ID and users:
            user_id = f"user_{user_id}"
        if user_id in users:
            user_id = f"{user_id}_{secrets.token_hex(3)}"
        salt, password_hash = _hash_password(password)
        now = _utcnow()
        users[user_id] = {
            "user_id": user_id,
            "username": username,
            "salt": salt,
            "password_hash": password_hash,
            "created_at": now,
        }
        store["users"] = users
        _write_store(store)
        return AuthUser(user_id=user_id, username=username, created_at=now)


def authenticate(username: str, password: str) -> AuthUser:
    username = username.strip()
    with _lock:
        store = _read_store()
        for uid, entry in (store.get("users") or {}).items():
            if str(entry.get("username") or "").lower() != username.lower():
                continue
            if not _verify_password(password, str(entry.get("salt") or ""), str(entry.get("password_hash") or "")):
                raise ValueError("invalid credentials")
            return AuthUser(
                user_id=str(entry.get("user_id") or uid),
                username=str(entry.get("username") or username),
                created_at=str(entry.get("created_at") or ""),
            )
    raise ValueError("invalid credentials")


def create_session(user_id: str) -> tuple[str, str]:
    """Return (access_token, csrf_token)."""
    access = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(24)
    with _lock:
        store = _read_store()
        sessions = dict(store.get("sessions") or {})
        sessions[access] = {
            "user_id": user_id,
            "csrf": csrf,
            "created_at": _utcnow(),
            "expires_at": time.time() + TOKEN_TTL_SECONDS,
        }
        store["sessions"] = sessions
        _write_store(store)
    return access, csrf


def revoke_session(access_token: str | None) -> None:
    if not access_token:
        return
    with _lock:
        store = _read_store()
        sessions = dict(store.get("sessions") or {})
        if access_token in sessions:
            sessions.pop(access_token, None)
            store["sessions"] = sessions
            _write_store(store)


def resolve_session(access_token: str | None, csrf_token: str | None = None, *, require_csrf: bool = False) -> str | None:
    if not access_token:
        return None
    with _lock:
        store = _read_store()
        sessions = store.get("sessions") or {}
        entry = sessions.get(access_token)
        if not entry:
            return None
        expires = float(entry.get("expires_at") or 0)
        if expires and time.time() > expires:
            sessions.pop(access_token, None)
            store["sessions"] = sessions
            _write_store(store)
            return None
        if require_csrf:
            if not csrf_token or not hmac.compare_digest(str(entry.get("csrf") or ""), csrf_token):
                return None
        return str(entry.get("user_id") or "")


def get_user(user_id: str) -> AuthUser | None:
    with _lock:
        entry = (_read_store().get("users") or {}).get(user_id)
        if not entry:
            return None
        return AuthUser(
            user_id=str(entry.get("user_id") or user_id),
            username=str(entry.get("username") or user_id),
            created_at=str(entry.get("created_at") or ""),
        )
