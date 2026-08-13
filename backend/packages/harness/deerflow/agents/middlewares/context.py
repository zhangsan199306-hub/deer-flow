"""Dynamic context, title, system coalescing, terminal response middlewares."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ModelRequest
from langchain_core.messages import AIMessage, SystemMessage
from langgraph.runtime import Runtime

from deerflow.agents.middlewares.helpers import (
    coalesce_system_messages,
    iter_messages,
    latest_human_text,
    message_text,
)
from deerflow.config.loader import get_config
from deerflow.persistence.paths import DEFAULT_USER_ID

logger = logging.getLogger(__name__)


class DynamicContextMiddleware(AgentMiddleware[AgentState]):
    """Inject date + memory context; optionally enqueue memory extraction."""

    def _context_block(self, state: AgentState) -> str:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        parts = [f"Current datetime: {now}"]
        cfg = get_config().memory
        if cfg.enabled:
            try:
                from deerflow.agents.memory.manager import MemoryManager

                user_id = str(state.get("user_id") or DEFAULT_USER_ID)
                mgr = MemoryManager(user_id=user_id)
                ctx = mgr.get_context(token_budget=cfg.injection_token_budget)
                if ctx:
                    parts.append("Memory:\n" + ctx)
            except Exception:  # noqa: BLE001
                logger.debug("Memory context unavailable", exc_info=True)
        extras = state.get("context_extras")
        if extras:
            parts.append(str(extras))
        return "\n\n".join(parts)

    def wrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        block = self._context_block(request.state if isinstance(request.state, dict) else dict(request.state or {}))
        messages = list(request.messages or [])
        messages = [SystemMessage(content=f"<dynamic_context>\n{block}\n</dynamic_context>"), *messages]
        return handler(request.override(messages=messages))

    async def awrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        state = request.state if isinstance(request.state, dict) else dict(request.state or {})
        block = self._context_block(state)
        messages = list(request.messages or [])
        messages = [SystemMessage(content=f"<dynamic_context>\n{block}\n</dynamic_context>"), *messages]
        return await handler(request.override(messages=messages))

    def after_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        cfg = get_config().memory
        if not (cfg.enabled and cfg.extract_after_turns):
            return None
        user_id = str(state.get("user_id") or DEFAULT_USER_ID)
        messages = iter_messages(state)
        # Fire-and-forget extraction
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._extract(user_id, messages))
        except RuntimeError:
            asyncio.run(self._extract(user_id, messages))
        return None

    async def aafter_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.after_agent(state, runtime)

    async def _extract(self, user_id: str, messages: list[Any]) -> None:
        try:
            from deerflow.agents.memory.manager import MemoryManager

            mgr = MemoryManager(user_id=user_id)
            await mgr.extract_from_messages(messages)
        except Exception:  # noqa: BLE001
            logger.debug("Memory extraction failed", exc_info=True)


class TitleMiddleware(AgentMiddleware[AgentState]):
    """Simple auto-title from the first human message when title is empty."""

    def before_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        title = state.get("title")
        if title and str(title).strip() and str(title) != "New conversation":
            return None
        text = latest_human_text(iter_messages(state)).strip().replace("\n", " ")
        if not text:
            return None
        return {"title": text[:72]}

    async def abefore_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.before_agent(state, runtime)


class SystemMessageCoalescingMiddleware(AgentMiddleware[AgentState]):
    """Merge adjacent system messages before the model call."""

    def wrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        messages = coalesce_system_messages(list(request.messages or []))
        return handler(request.override(messages=messages))

    async def awrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        messages = coalesce_system_messages(list(request.messages or []))
        return await handler(request.override(messages=messages))


class TerminalResponseMiddleware(AgentMiddleware[AgentState]):
    """Ensure the turn ends with a user-visible AI message when tools left none."""

    def after_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        messages = iter_messages(state)
        if not messages:
            return {"messages": [AIMessage(content="Done.")]}
        last = messages[-1]
        last_type = getattr(last, "type", None)
        if isinstance(last, AIMessage) or last_type == "ai":
            text = message_text(getattr(last, "content", ""))
            tool_calls = getattr(last, "tool_calls", None) or []
            if text.strip() and not tool_calls:
                return None
        return {
            "messages": [
                AIMessage(
                    content="I've finished the tool work for this turn. Tell me if you want anything else."
                )
            ]
        }

    async def aafter_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.after_agent(state, runtime)
