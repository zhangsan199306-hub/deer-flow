"""Thread metadata + message snapshot persistence as JSON files."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from deerflow.persistence.paths import DEFAULT_USER_ID, thread_dir, thread_user_data_dir, threads_dir

META_FILENAME = "meta.json"
MESSAGES_FILENAME = "messages.json"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def create_thread(
    *,
    title: str | None = None,
    user_id: str = DEFAULT_USER_ID,
    thread_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tid = thread_id or str(uuid.uuid4())
    tdir = thread_dir(tid, user_id)
    thread_user_data_dir(tid, user_id)
    now = _utcnow()
    meta = {
        "thread_id": tid,
        "user_id": user_id,
        "title": title or "New conversation",
        "created_at": now,
        "updated_at": now,
        "metadata": metadata or {},
        "status": "idle",
    }
    _write_json(tdir / META_FILENAME, meta)
    _write_json(tdir / MESSAGES_FILENAME, {"messages": []})
    return meta


def list_threads(user_id: str = DEFAULT_USER_ID) -> list[dict[str, Any]]:
    root = threads_dir(user_id)
    items: list[dict[str, Any]] = []
    for child in root.iterdir():
        if not child.is_dir():
            continue
        meta_path = child / META_FILENAME
        if not meta_path.exists():
            continue
        try:
            items.append(_read_json(meta_path, {}))
        except json.JSONDecodeError:
            continue
    items.sort(key=lambda m: m.get("updated_at") or "", reverse=True)
    return items


def get_thread(thread_id: str, user_id: str = DEFAULT_USER_ID) -> dict[str, Any] | None:
    meta_path = thread_dir(thread_id, user_id) / META_FILENAME
    if not meta_path.exists():
        return None
    return _read_json(meta_path, None)


def update_thread_meta(
    thread_id: str,
    *,
    user_id: str = DEFAULT_USER_ID,
    **fields: Any,
) -> dict[str, Any]:
    meta = get_thread(thread_id, user_id)
    if meta is None:
        raise KeyError(f"thread not found: {thread_id}")
    meta.update(fields)
    meta["updated_at"] = _utcnow()
    _write_json(thread_dir(thread_id, user_id) / META_FILENAME, meta)
    return meta


def load_messages(thread_id: str, user_id: str = DEFAULT_USER_ID) -> list[dict[str, Any]]:
    path = thread_dir(thread_id, user_id) / MESSAGES_FILENAME
    data = _read_json(path, {"messages": []})
    return list(data.get("messages") or [])


def save_messages(
    thread_id: str,
    messages: list[dict[str, Any]],
    *,
    user_id: str = DEFAULT_USER_ID,
) -> None:
    path = thread_dir(thread_id, user_id) / MESSAGES_FILENAME
    _write_json(path, {"messages": messages})
    # bump updated_at
    try:
        update_thread_meta(thread_id, user_id=user_id)
    except KeyError:
        pass


def append_messages(
    thread_id: str,
    new_messages: list[dict[str, Any]],
    *,
    user_id: str = DEFAULT_USER_ID,
) -> list[dict[str, Any]]:
    messages = load_messages(thread_id, user_id)
    messages.extend(new_messages)
    save_messages(thread_id, messages, user_id=user_id)
    return messages


def message_to_dict(message: Any) -> dict[str, Any]:
    """Serialize a LangChain message (or mapping) to a JSON-friendly dict."""
    if isinstance(message, dict):
        return message
    if hasattr(message, "model_dump"):
        data = message.model_dump()
        # Prefer type/name for role
        msg_type = getattr(message, "type", None) or data.get("type")
        return {
            "type": msg_type,
            "content": data.get("content"),
            "id": data.get("id"),
            "name": data.get("name"),
            "tool_calls": data.get("tool_calls"),
            "tool_call_id": data.get("tool_call_id"),
            "additional_kwargs": data.get("additional_kwargs") or {},
        }
    return {"type": "unknown", "content": str(message)}
