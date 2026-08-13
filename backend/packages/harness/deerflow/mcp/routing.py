"""Optional MCP routing middleware — auto-promote tools by routing_hints."""

from __future__ import annotations

from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langgraph.runtime import Runtime

from deerflow.agents.middlewares.helpers import iter_messages, latest_human_text
from deerflow.mcp.tools import auto_promote_by_hints


class McpRoutingMiddleware(AgentMiddleware[AgentState]):
    """Before the model runs, promote MCP tools matching routing_hints in the latest user text."""

    def before_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        text = latest_human_text(iter_messages(state))
        promoted = auto_promote_by_hints(text)
        if not promoted:
            return None
        existing = list(state.get("promoted") or [])
        merged = list(dict.fromkeys([*existing, *promoted]))
        return {"promoted": merged}

    async def abefore_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.before_model(state, runtime)
