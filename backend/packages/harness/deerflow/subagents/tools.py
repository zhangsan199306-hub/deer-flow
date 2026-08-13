"""Lead-agent `task` tool for spawning subagents (no nesting)."""

from __future__ import annotations

import uuid
from typing import Any

from langchain_core.tools import StructuredTool, tool
from pydantic import BaseModel, Field

from deerflow.persistence.paths import DEFAULT_USER_ID
from deerflow.subagents.executor import SubagentExecutor
from deerflow.subagents.registry import list_subagents


class TaskArgs(BaseModel):
    prompt: str = Field(description="Task instructions for the subagent")
    agent: str = Field(
        default="general-purpose",
        description="Subagent type: general-purpose | bash",
    )
    description: str | None = Field(
        default=None,
        description="Short label for the delegation",
    )


def build_task_tool(
    *,
    thread_id: str,
    user_id: str = DEFAULT_USER_ID,
    model_name: str | None = None,
    thinking_enabled: bool = False,
    allow_nested: bool = False,
) -> StructuredTool:
    """Build a `task` tool bound to the parent thread sandbox."""

    @tool("task", args_schema=TaskArgs)
    async def task(
        prompt: str,
        agent: str = "general-purpose",
        description: str | None = None,
    ) -> str:
        """Delegate work to a subagent sharing this thread's sandbox. Cannot nest task calls."""
        if not allow_nested and "::sub::" in thread_id:
            return "Error: nested subagents are not allowed. Complete the task yourself."

        parent_thread = thread_id.split("::sub::", 1)[0]
        did = str(uuid.uuid4())
        executor = SubagentExecutor(
            thread_id=parent_thread,
            user_id=user_id,
            model_name=model_name,
            thinking_enabled=thinking_enabled,
        )
        result = await executor.run(agent_name=agent, prompt=prompt, delegation_id=did)
        label = description or agent
        if not result.get("ok"):
            return f"Subagent `{label}` failed: {result.get('error')}"
        return f"[subagent:{result.get('agent')} id={result.get('id')}]\n{result.get('result')}"

    return task


# Default unbound tool (uses env defaults) for import convenience / schemas
task = build_task_tool(thread_id="default")


def available_subagent_help() -> str:
    lines = ["Available subagents:"]
    for item in list_subagents():
        lines.append(f"- {item['name']}: {item['description']}")
    return "\n".join(lines)
