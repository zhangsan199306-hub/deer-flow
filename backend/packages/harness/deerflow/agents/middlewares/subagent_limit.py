"""SubagentLimitMiddleware — enforce max concurrent / max total task calls."""

from __future__ import annotations

from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.runtime import Runtime

from deerflow.config.loader import get_config


class SubagentLimitMiddleware(AgentMiddleware[AgentState]):
    """Reject `task` tool calls that exceed configured subagent limits."""

    def before_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        counts = dict(state.get("subagent_counts") or {})
        counts.setdefault("total", 0)
        counts.setdefault("active", 0)
        return {"subagent_counts": counts}

    async def abefore_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.before_agent(state, runtime)

    def _check_or_reject(self, request: ToolCallRequest) -> ToolMessage | None:
        call = request.tool_call or {}
        if call.get("name") != "task":
            return None
        cfg = get_config().subagents
        max_total = cfg.resolved_max_total()
        max_concurrent = cfg.resolved_max_concurrent()
        state = request.state if isinstance(request.state, dict) else dict(request.state or {})
        counts = dict(state.get("subagent_counts") or {})
        total = int(counts.get("total") or 0)
        active = int(counts.get("active") or 0)
        if total >= max_total:
            return ToolMessage(
                content=(
                    f"Subagent limit reached: max_total={max_total}. "
                    "Finish existing work or start a new run."
                ),
                tool_call_id=str(call.get("id") or ""),
                name="task",
                status="error",
            )
        if active >= max_concurrent:
            return ToolMessage(
                content=(
                    f"Too many concurrent subagents: max_concurrent={max_concurrent}. "
                    "Wait for one to finish."
                ),
                tool_call_id=str(call.get("id") or ""),
                name="task",
                status="error",
            )
        return None

    def wrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        rejected = self._check_or_reject(request)
        if rejected is not None:
            return rejected
        call = request.tool_call or {}
        if call.get("name") == "task":
            # counts are updated by the task tool via Command/state when possible;
            # here we only gate.
            pass
        return handler(request)

    async def awrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        rejected = self._check_or_reject(request)
        if rejected is not None:
            return rejected
        return await handler(request)
