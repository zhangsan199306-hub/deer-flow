"""Skill-related middlewares."""

from __future__ import annotations

import re
from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ModelRequest, ToolCallRequest
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.runtime import Runtime

from deerflow.agents.middlewares.helpers import iter_messages, message_text

SLASH_SKILL_RE = re.compile(r"(?:^|\s)/([a-zA-Z0-9][\w-]*)")


class SkillActivationMiddleware(AgentMiddleware[AgentState]):
    """Detect `/skill-name` slash activation and attach skill metadata to state."""

    def before_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:  # noqa: ARG002
        messages = iter_messages(state)
        activated: list[dict[str, Any]] = []
        for msg in messages:
            if not (isinstance(msg, HumanMessage) or getattr(msg, "type", None) == "human"):
                continue
            text = message_text(getattr(msg, "content", ""))
            for match in SLASH_SKILL_RE.finditer(text):
                name = match.group(1)
                if name in {"goal", "compact", "skill"}:
                    continue
                activated.append({"name": name, "source": "slash"})
        if not activated:
            return None
        try:
            from deerflow.skills.loader import get_skill, list_skill_metadata

            meta_by_name = {m["name"]: m for m in list_skill_metadata(enabled_only=True)}
            resolved = []
            for item in activated:
                skill = meta_by_name.get(item["name"]) or get_skill(item["name"])
                if skill:
                    resolved.append({**skill, "source": item["source"]})
            if not resolved:
                return None
            return {"skill_context": resolved}
        except Exception:  # noqa: BLE001
            return {"skill_context": activated}

    async def abefore_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        return self.before_model(state, runtime)

    def wrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        state = request.state if isinstance(request.state, dict) else dict(request.state or {})
        skills = state.get("skill_context") or []
        if not skills:
            return handler(request)
        lines = ["Active skills for this turn:"]
        for skill in skills:
            lines.append(
                f"- {skill.get('name')}: {skill.get('description') or '(no description)'}"
                f" — use describe_skill for full instructions"
            )
        messages = [
            SystemMessage(content="<active_skills>\n" + "\n".join(lines) + "\n</active_skills>"),
            *list(request.messages or []),
        ]
        return handler(request.override(messages=messages))

    async def awrap_model_call(self, request: ModelRequest, handler):  # type: ignore[no-untyped-def]
        state = request.state if isinstance(request.state, dict) else dict(request.state or {})
        skills = state.get("skill_context") or []
        if not skills:
            return await handler(request)
        lines = ["Active skills for this turn:"]
        for skill in skills:
            lines.append(
                f"- {skill.get('name')}: {skill.get('description') or '(no description)'}"
                f" — use describe_skill for full instructions"
            )
        messages = [
            SystemMessage(content="<active_skills>\n" + "\n".join(lines) + "\n</active_skills>"),
            *list(request.messages or []),
        ]
        return await handler(request.override(messages=messages))


class SkillToolPolicyMiddleware(AgentMiddleware[AgentState]):
    """Block describe_skill for disabled skills; allow otherwise."""

    def wrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        call = request.tool_call or {}
        if call.get("name") != "describe_skill":
            return handler(request)
        args = call.get("args") or {}
        skill_name = str(args.get("name") or args.get("skill_name") or "")
        try:
            from deerflow.skills.loader import is_skill_enabled

            if skill_name and not is_skill_enabled(skill_name):
                return ToolMessage(
                    content=f"Skill `{skill_name}` is disabled in extensions_config.json.",
                    tool_call_id=str(call.get("id") or ""),
                    name="describe_skill",
                    status="error",
                )
        except Exception:  # noqa: BLE001
            pass
        return handler(request)

    async def awrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        call = request.tool_call or {}
        if call.get("name") != "describe_skill":
            return await handler(request)
        args = call.get("args") or {}
        skill_name = str(args.get("name") or args.get("skill_name") or "")
        try:
            from deerflow.skills.loader import is_skill_enabled

            if skill_name and not is_skill_enabled(skill_name):
                return ToolMessage(
                    content=f"Skill `{skill_name}` is disabled in extensions_config.json.",
                    tool_call_id=str(call.get("id") or ""),
                    name="describe_skill",
                    status="error",
                )
        except Exception:  # noqa: BLE001
            pass
        return await handler(request)
