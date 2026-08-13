"""InputSanitizationMiddleware — clean human/input text before the model."""

from __future__ import annotations

from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ModelRequest, ModelResponse
from langchain_core.messages import HumanMessage
from langgraph.runtime import Runtime

from deerflow.agents.middlewares.helpers import message_text, sanitize_text


class InputSanitizationMiddleware(AgentMiddleware[AgentState]):
    """Strip control characters from recent human messages."""

    def wrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        messages = list(request.messages or [])
        changed = False
        new_messages = []
        for msg in messages:
            if isinstance(msg, HumanMessage) or getattr(msg, "type", None) == "human":
                text = message_text(msg.content)
                cleaned = sanitize_text(text, redact_secrets=False).strip()
                if cleaned != text:
                    changed = True
                    new_messages.append(HumanMessage(content=cleaned, id=getattr(msg, "id", None)))
                else:
                    new_messages.append(msg)
            else:
                new_messages.append(msg)
        if changed:
            request = request.override(messages=new_messages)
        return handler(request)

    async def awrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        messages = list(request.messages or [])
        changed = False
        new_messages = []
        for msg in messages:
            if isinstance(msg, HumanMessage) or getattr(msg, "type", None) == "human":
                text = message_text(msg.content)
                cleaned = sanitize_text(text, redact_secrets=False).strip()
                if cleaned != text:
                    changed = True
                    new_messages.append(HumanMessage(content=cleaned, id=getattr(msg, "id", None)))
                else:
                    new_messages.append(msg)
            else:
                new_messages.append(msg)
        if changed:
            request = request.override(messages=new_messages)
        return await handler(request)

    def before_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        return None
