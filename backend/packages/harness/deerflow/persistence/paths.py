"""DEER_FLOW_HOME path helpers."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_USER_ID = "local"
VIRTUAL_USER_DATA_ROOT = "/mnt/user-data"


def get_deer_flow_home() -> Path:
    raw = os.environ.get("DEER_FLOW_HOME", ".deer-flow")
    path = Path(raw).expanduser()
    if not path.is_absolute():
        # Resolve relative to cwd so gateway launches are predictable
        path = (Path.cwd() / path).resolve()
    else:
        path = path.resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def user_dir(user_id: str = DEFAULT_USER_ID) -> Path:
    path = get_deer_flow_home() / "users" / user_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def threads_dir(user_id: str = DEFAULT_USER_ID) -> Path:
    path = user_dir(user_id) / "threads"
    path.mkdir(parents=True, exist_ok=True)
    return path


def thread_dir(thread_id: str, user_id: str = DEFAULT_USER_ID) -> Path:
    path = threads_dir(user_id) / thread_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def thread_user_data_dir(thread_id: str, user_id: str = DEFAULT_USER_ID) -> Path:
    """Real host path for /mnt/user-data under a thread."""
    base = thread_dir(thread_id, user_id) / "user-data"
    for name in ("uploads", "workspace", "outputs"):
        (base / name).mkdir(parents=True, exist_ok=True)
    return base


def virtual_to_real(
    virtual_path: str,
    *,
    thread_id: str,
    user_id: str = DEFAULT_USER_ID,
) -> Path:
    """Map /mnt/user-data/... to the thread's real user-data directory."""
    root = thread_user_data_dir(thread_id, user_id)
    normalized = virtual_path.replace("\\", "/")
    prefix = VIRTUAL_USER_DATA_ROOT.rstrip("/")
    if normalized == prefix or normalized == prefix + "/":
        return root
    if normalized.startswith(prefix + "/"):
        rel = normalized[len(prefix) + 1 :]
        return (root / rel).resolve()
    # Already a relative path under user-data
    if not Path(normalized).is_absolute():
        return (root / normalized).resolve()
    # Absolute host path — only allow under thread root
    candidate = Path(normalized).resolve()
    thread_root = thread_dir(thread_id, user_id).resolve()
    if thread_root in candidate.parents or candidate == thread_root:
        return candidate
    raise ValueError(f"Path escapes thread sandbox: {virtual_path}")


def ensure_within_thread(real_path: Path, thread_id: str, user_id: str = DEFAULT_USER_ID) -> Path:
    resolved = real_path.resolve()
    root = thread_dir(thread_id, user_id).resolve()
    if root not in resolved.parents and resolved != root:
        raise ValueError(f"Path escapes thread sandbox: {real_path}")
    return resolved
