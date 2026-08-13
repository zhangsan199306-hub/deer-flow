"""Error handling + dangling tool-call middlewares."""

from __future__ import annotations

import logging
from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ModelRequest, ModelResponse, ToolCallRequest
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.runtime import Runtime

from deerflow.agents.middlewares.helpers import dangling_tool_placeholders, iter_messages

logger = logging.getLogger(__name__)


class DanglingToolCallMiddleware(AgentMiddleware[AgentState]):
    """Fill missing ToolMessages so the model loop can continue."""

    def before_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        messages = iter_messages(state)
        placeholders = dangling_tool_placeholders(messages)
        if not placeholders:
            return None
        return {"messages": placeholders}

    async def abefore_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.before_model(state, runtime)


class LLMErrorHandlingMiddleware(AgentMiddleware[AgentState]):
    """Catch model failures and return a recoverable AIMessage."""

    def wrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        try:
            return handler(request)
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM call failed")
            return ModelResponse(
                result=[
                    AIMessage(
                        content=(
                            "I hit an error talking to the language model "
                            f"({type(exc).__name__}: {exc}). Please try again or switch models."
                        )
                    )
                ]
            )

    async def awrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        try:
            return await handler(request)
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM call failed")
            return ModelResponse(
                result=[
                    AIMessage(
                        content=(
                            "I hit an error talking to the language model "
                            f"({type(exc).__name__}: {exc}). Please try again or switch models."
                        )
                    )
                ]
            )


class ToolErrorHandlingMiddleware(AgentMiddleware[AgentState]):
    """Convert tool exceptions into ToolMessage errors instead of crashing the run."""

    def wrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        try:
            return handler(request)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Tool call failed: %s", (request.tool_call or {}).get("name"))
            tcid = str((request.tool_call or {}).get("id") or "")
            name = str((request.tool_call or {}).get("name") or "tool")
            return ToolMessage(
                content=f"Error running `{name}`: {type(exc).__name__}: {exc}",
                tool_call_id=tcid,
                name=name,
                status="error",
            )

    async def awrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        try:
            return await handler(request)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Tool call failed: %s", (request.tool_call or {}).get("name"))
            tcid = str((request.tool_call or {}).get("id") or "")
            name = str((request.tool_call or {}).get("name") or "tool")
            return ToolMessage(
                content=f"Error running `{name}`: {type(exc).__name__}: {exc}",
                tool_call_id=tcid,
                name=name,
                status="error",
            )
