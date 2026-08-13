"""Subagent registry — built-in general-purpose and bash agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class SubagentSpec:
    name: str
    description: str
    system_prompt: str
    tools: list[str] = field(default_factory=list)
    # factory override optional
    builder: Callable[..., Any] | None = None


GENERAL_PURPOSE = SubagentSpec(
    name="general-purpose",
    description="General helper for multi-step research, writing, and file work in the shared sandbox.",
    system_prompt=(
        "You are a focused subagent. Complete the delegated task thoroughly. "
        "Use sandbox tools as needed. Do not ask clarifying questions unless blocked. "
        "You cannot spawn further subagents. Return a concise final answer."
    ),
    tools=["bash", "read_file", "write_file", "str_replace", "ls", "web_search", "web_fetch"],
)

BASH = SubagentSpec(
    name="bash",
    description="Shell-focused subagent for running commands and inspecting the workspace.",
    system_prompt=(
        "You are a bash specialist subagent. Prefer `bash`, `ls`, and `read_file`. "
        "Keep changes minimal and report stdout/stderr clearly. No nested subagents."
    ),
    tools=["bash", "ls", "read_file", "write_file", "str_replace"],
)

_REGISTRY: dict[str, SubagentSpec] = {
    GENERAL_PURPOSE.name: GENERAL_PURPOSE,
    BASH.name: BASH,
}


def get_subagent(name: str) -> SubagentSpec | None:
    return _REGISTRY.get(name)


def list_subagents() -> list[dict[str, str]]:
    return [
        {"name": s.name, "description": s.description}
        for s in _REGISTRY.values()
    ]


def register_subagent(spec: SubagentSpec) -> None:
    _REGISTRY[spec.name] = spec
