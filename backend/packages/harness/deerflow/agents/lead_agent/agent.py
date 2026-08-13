"""Lead agent factory — compile a tool-calling agent with middleware."""

from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.state import CompiledStateGraph

from deerflow.agents.lead_agent.prompt import apply_prompt_template
from deerflow.agents.lead_agent.thread_state import ThreadState
from deerflow.agents.middlewares import build_middlewares
from deerflow.config.loader import get_config
from deerflow.models.factory import create_chat_model
from deerflow.persistence.paths import DEFAULT_USER_ID
from deerflow.sandbox.tools import get_available_tools
from deerflow.skills.loader import format_skills_for_prompt

# Process-local checkpointer (no database). Thread snapshots are also saved as JSON.
_memory_saver = MemorySaver()


def get_checkpointer() -> MemorySaver:
    return _memory_saver


def make_lead_agent(config: RunnableConfig | None = None) -> CompiledStateGraph:
    """
    Build the lead agent graph.

    Runtime knobs are read from config["configurable"]:
      model_name, thinking_enabled, thread_id, user_id, run_id, ...
    """
    configurable: dict[str, Any] = {}
    if config:
        configurable = dict(config.get("configurable") or {})

    model_name = configurable.get("model_name")
    thinking_enabled = bool(configurable.get("thinking_enabled", False))
    thread_id = configurable.get("thread_id") or "default"
    user_id = configurable.get("user_id") or get_config().app.default_user_id or DEFAULT_USER_ID
    agent_name = configurable.get("agent_name") or "DeerFlow"
    is_subagent = bool(configurable.get("is_subagent", False))

    model = create_chat_model(model_name, thinking_enabled=thinking_enabled)
    tools = get_available_tools(
        thread_id=str(thread_id).split("::sub::", 1)[0],
        user_id=str(user_id),
        is_subagent=is_subagent,
        model_name=model_name,
        thinking_enabled=thinking_enabled,
    )
    skills_section = format_skills_for_prompt(enabled_only=True) if get_config().skills.enabled else None
    system_prompt = apply_prompt_template(
        agent_name=str(agent_name),
        skills_section=skills_section,
    )
    middlewares = build_middlewares(configurable=configurable, is_subagent=is_subagent)

    graph = create_agent(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
        middleware=middlewares,
        state_schema=ThreadState,
        checkpointer=get_checkpointer(),
        name="lead_agent" if not is_subagent else "subagent",
    )
    return graph


# Convenience export for langgraph.json / LangGraph Studio
def lead_agent(config: RunnableConfig | None = None) -> CompiledStateGraph:
    return make_lead_agent(config)
