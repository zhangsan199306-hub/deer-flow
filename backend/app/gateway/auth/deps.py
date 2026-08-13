"""Auth helpers — resolve request user_id with local bypass."""

from __future__ import annotations

from fastapi import Request

from app.gateway.auth import store as auth_store
from deerflow.config.loader import get_config
from deerflow.persistence.paths import DEFAULT_USER_ID


def default_user_id() -> str:
    try:
        return get_config().app.default_user_id or DEFAULT_USER_ID
    except Exception:  # noqa: BLE001
        return DEFAULT_USER_ID


def resolve_user_id(request: Request | None = None, *, explicit: str | None = None) -> str:
    """Prefer explicit → request.state.user_id → local bypass / default."""
    if explicit:
        return explicit
    if request is not None:
        uid = getattr(request.state, "user_id", None)
        if uid:
            return str(uid)
    if auth_store.auth_bypass_enabled() and not auth_store.has_users():
        return default_user_id()
    return default_user_id()
