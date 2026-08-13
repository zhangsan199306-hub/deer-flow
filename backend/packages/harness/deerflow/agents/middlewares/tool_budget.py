"""Tool output budget + result sanitization middlewares."""

from __future__ import annotations

from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from deerflow.agents.middlewares.helpers import message_text, sanitize_text, truncate_text
from deerflow.config.loader import get_config


class ToolOutputBudgetMiddleware(AgentMiddleware[AgentState]):
    """Truncate oversized tool results."""

    def __init__(self, max_chars: int | None = None) -> None:
        super().__init__()
        self.max_chars = max_chars

    def _limit_for(self, tool_name: str) -> int:
        cfg = get_config().tool_budgets
        if self.max_chars is not None:
            return self.max_chars
        if tool_name == "bash":
            return cfg.max_bash_output_chars
        return cfg.max_tool_result_chars

    def _truncate_result(self, result: ToolMessage | Command[Any], tool_name: str) -> ToolMessage | Command[Any]:
        if isinstance(result, Command):
            return result
        if not isinstance(result, ToolMessage):
            return result
        text = message_text(result.content)
        limited = truncate_text(text, self._limit_for(tool_name), label=f"{tool_name} result")
        if limited == text:
            return result
        return ToolMessage(
            content=limited,
            tool_call_id=result.tool_call_id,
            name=getattr(result, "name", None) or tool_name,
            id=getattr(result, "id", None),
        )

    def wrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        name = str((request.tool_call or {}).get("name") or "tool")
        result = handler(request)
        return self._truncate_result(result, name)

    async def awrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        name = str((request.tool_call or {}).get("name") or "tool")
        result = await handler(request)
        return self._truncate_result(result, name)


class ToolResultSanitizationMiddleware(AgentMiddleware[AgentState]):
    """Redact secrets / control chars from tool outputs."""

    def _sanitize_result(self, result: ToolMessage | Command[Any], tool_name: str) -> ToolMessage | Command[Any]:
        if isinstance(result, Command):
            return result
        if not isinstance(result, ToolMessage):
            return result
        text = message_text(result.content)
        cleaned = sanitize_text(text, redact_secrets=True)
        if cleaned == text:
            return result
        return ToolMessage(
            content=cleaned,
            tool_call_id=result.tool_call_id,
            name=getattr(result, "name", None) or tool_name,
            id=getattr(result, "id", None),
        )

    def wrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        name = str((request.tool_call or {}).get("name") or "tool")
        return self._sanitize_result(handler(request), name)

    async def awrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        name = str((request.tool_call or {}).get("name") or "tool")
        return self._sanitize_result(await handler(request), name)
