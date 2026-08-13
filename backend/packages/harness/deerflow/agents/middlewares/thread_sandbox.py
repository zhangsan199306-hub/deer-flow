"""ThreadDataMiddleware + SandboxMiddleware."""

from __future__ import annotations

from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langgraph.runtime import Runtime

from deerflow.persistence.paths import DEFAULT_USER_ID, thread_user_data_dir
from deerflow.sandbox.provider import get_sandbox_for_thread


class ThreadDataMiddleware(AgentMiddleware[AgentState]):
    """Ensure thread user-data directories exist and are reflected in state."""

    def before_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        thread_id = str(state.get("thread_id") or "default")
        user_id = str(state.get("user_id") or DEFAULT_USER_ID)
        base = thread_user_data_dir(thread_id, user_id)
        thread_data = dict(state.get("thread_data") or {})
        thread_data.update(
            {
                "thread_id": thread_id,
                "user_id": user_id,
                "user_data_dir": str(base),
                "uploads": str(base / "uploads"),
                "workspace": str(base / "workspace"),
                "outputs": str(base / "outputs"),
            }
        )
        return {
            "thread_id": thread_id,
            "user_id": user_id,
            "thread_data": thread_data,
        }

    async def abefore_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.before_agent(state, runtime)


class SandboxMiddleware(AgentMiddleware[AgentState]):
    """Attach sandbox id (and ensure sandbox exists) on the thread state."""

    def before_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        thread_id = str(state.get("thread_id") or "default")
        user_id = str(state.get("user_id") or DEFAULT_USER_ID)
        sandbox = get_sandbox_for_thread(thread_id, user_id=user_id)
        sandbox_meta = {
            "id": getattr(sandbox, "sandbox_id", None),
            "thread_id": thread_id,
            "user_id": user_id,
        }
        return {"sandbox": sandbox_meta}

    async def abefore_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.before_agent(state, runtime)
