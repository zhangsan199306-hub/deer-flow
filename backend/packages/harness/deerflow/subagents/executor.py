"""SubagentExecutor — run a registered subagent sharing the parent sandbox."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig

from deerflow.agents.lead_agent.thread_state import ThreadState
from deerflow.agents.middlewares import build_middlewares
from deerflow.models.factory import create_chat_model
from deerflow.persistence.paths import DEFAULT_USER_ID
from deerflow.sandbox.tools import build_sandbox_tools
from deerflow.subagents.registry import SubagentSpec, get_subagent

logger = logging.getLogger(__name__)


class SubagentExecutor:
    """Execute a one-shot subagent run against the parent thread sandbox."""

    def __init__(
        self,
        *,
        thread_id: str,
        user_id: str = DEFAULT_USER_ID,
        model_name: str | None = None,
        thinking_enabled: bool = False,
    ) -> None:
        self.thread_id = thread_id
        self.user_id = user_id
        self.model_name = model_name
        self.thinking_enabled = thinking_enabled

    def _tools_for(self, spec: SubagentSpec) -> list[Any]:
        sandbox_tools = build_sandbox_tools(thread_id=self.thread_id, user_id=self.user_id)
        by_name = {t.name: t for t in sandbox_tools}
        # Community tools (optional)
        try:
            from deerflow.community.web_fetch import web_fetch
            from deerflow.community.web_search import web_search

            by_name[web_search.name] = web_search
            by_name[web_fetch.name] = web_fetch
        except Exception:  # noqa: BLE001
            logger.debug("Community tools unavailable for subagent", exc_info=True)

        if not spec.tools:
            return list(by_name.values())
        selected = [by_name[n] for n in spec.tools if n in by_name]
        return selected or list(sandbox_tools)

    async def run(self, *, agent_name: str, prompt: str, delegation_id: str | None = None) -> dict[str, Any]:
        spec = get_subagent(agent_name)
        if spec is None:
            return {
                "ok": False,
                "error": f"Unknown subagent: {agent_name}",
                "id": delegation_id or str(uuid.uuid4()),
            }
        did = delegation_id or str(uuid.uuid4())
        model = create_chat_model(self.model_name, thinking_enabled=self.thinking_enabled)
        tools = self._tools_for(spec)
        middlewares = build_middlewares(is_subagent=True)
        graph = create_agent(
            model=model,
            tools=tools,
            system_prompt=spec.system_prompt,
            middleware=middlewares,
            state_schema=ThreadState,
            name=f"subagent:{spec.name}",
        )
        config: RunnableConfig = {
            "configurable": {
                "thread_id": f"{self.thread_id}::sub::{did}",
                "user_id": self.user_id,
                "model_name": self.model_name,
            },
            "recursion_limit": 40,
        }
        input_state: dict[str, Any] = {
            "messages": [HumanMessage(content=prompt)],
            "thread_id": self.thread_id,  # share parent sandbox paths
            "user_id": self.user_id,
            "thread_data": {"thread_id": self.thread_id, "user_id": self.user_id},
            "artifacts": [],
            "todos": [],
            "uploaded_files": [],
            "viewed_images": [],
            "goal": None,
            "promoted": [],
            "delegations": [],
            "skill_context": [],
            "subagent_counts": {"total": 0, "active": 0},
        }
        try:
            result = await graph.ainvoke(input_state, config=config)
            messages = result.get("messages") or []
            final_text = ""
            for msg in reversed(messages):
                if isinstance(msg, AIMessage) or getattr(msg, "type", None) == "ai":
                    content = getattr(msg, "content", "")
                    if isinstance(content, str) and content.strip():
                        final_text = content
                        break
                    if content:
                        final_text = str(content)
                        break
            return {
                "ok": True,
                "id": did,
                "agent": spec.name,
                "result": final_text or "(subagent finished with no text)",
                "status": "completed",
            }
        except Exception as exc:  # noqa: BLE001
            logger.exception("Subagent %s failed", spec.name)
            return {
                "ok": False,
                "id": did,
                "agent": spec.name,
                "error": f"{type(exc).__name__}: {exc}",
                "status": "failed",
            }
