"""Sandbox provider registry / factory."""

from __future__ import annotations

import importlib
import uuid
from typing import Any

from deerflow.config.loader import get_config
from deerflow.persistence.paths import DEFAULT_USER_ID
from deerflow.sandbox.local import LocalExecutionSandbox
from deerflow.sandbox.sandbox import Sandbox

_sandboxes: dict[str, Sandbox] = {}


def _import_provider(dotted: str) -> Any:
    if ":" in dotted:
        module_name, attr = dotted.split(":", 1)
    else:
        module_name, attr = dotted.rsplit(".", 1)
    module = importlib.import_module(module_name)
    return getattr(module, attr)


class LocalSandboxProvider:
    """Default provider: one LocalExecutionSandbox per thread."""

    def get(
        self,
        thread_id: str,
        *,
        user_id: str = DEFAULT_USER_ID,
        sandbox_id: str | None = None,
    ) -> Sandbox:
        key = f"{user_id}:{thread_id}"
        existing = _sandboxes.get(key)
        if existing is not None:
            return existing
        sid = sandbox_id or f"local-{thread_id}-{uuid.uuid4().hex[:8]}"
        sandbox = LocalExecutionSandbox(sid, thread_id=thread_id, user_id=user_id)
        _sandboxes[key] = sandbox
        return sandbox

    async def release(self, thread_id: str, *, user_id: str = DEFAULT_USER_ID) -> None:
        key = f"{user_id}:{thread_id}"
        sandbox = _sandboxes.pop(key, None)
        if sandbox is not None:
            await sandbox.cleanup()


def get_sandbox_for_thread(
    thread_id: str,
    *,
    user_id: str = DEFAULT_USER_ID,
) -> Sandbox:
    """Resolve configured provider and return a sandbox for the thread."""
    use = get_config().sandbox.use
    try:
        provider_cls = _import_provider(use)
        provider = provider_cls()
    except Exception:
        provider = LocalSandboxProvider()
    if hasattr(provider, "get"):
        return provider.get(thread_id, user_id=user_id)
    # Fallback if misconfigured
    return LocalSandboxProvider().get(thread_id, user_id=user_id)
