"""Compose the lead-agent middleware chain."""

from __future__ import annotations

from typing import Any

from langchain.agents.middleware import AgentMiddleware

from deerflow.agents.middlewares.clarification import ClarificationMiddleware
from deerflow.agents.middlewares.context import (
    DynamicContextMiddleware,
    SystemMessageCoalescingMiddleware,
    TerminalResponseMiddleware,
    TitleMiddleware,
)
from deerflow.agents.middlewares.errors import (
    DanglingToolCallMiddleware,
    LLMErrorHandlingMiddleware,
    ToolErrorHandlingMiddleware,
)
from deerflow.agents.middlewares.input_sanitization import InputSanitizationMiddleware
from deerflow.agents.middlewares.skills_mw import SkillActivationMiddleware, SkillToolPolicyMiddleware
from deerflow.agents.middlewares.subagent_limit import SubagentLimitMiddleware
from deerflow.agents.middlewares.thread_sandbox import SandboxMiddleware, ThreadDataMiddleware
from deerflow.agents.middlewares.tool_budget import (
    ToolOutputBudgetMiddleware,
    ToolResultSanitizationMiddleware,
)
from deerflow.config.loader import get_config


def build_middlewares(
    *,
    configurable: dict[str, Any] | None = None,
    is_subagent: bool = False,
) -> list[AgentMiddleware]:
    """
    Build ordered middleware instances for the lead agent.

    ClarificationMiddleware is always last. Subagent graphs omit skill/subagent/title
    pieces that are lead-only.
    """
    _ = configurable  # reserved for per-run toggles
    cfg = get_config()
    chain: list[AgentMiddleware] = [
        InputSanitizationMiddleware(),
        ToolOutputBudgetMiddleware(),
        ToolResultSanitizationMiddleware(),
        ThreadDataMiddleware(),
        SandboxMiddleware(),
        DanglingToolCallMiddleware(),
        LLMErrorHandlingMiddleware(),
        ToolErrorHandlingMiddleware(),
        DynamicContextMiddleware(),
    ]
    if cfg.skills.enabled and not is_subagent:
        chain.append(SkillActivationMiddleware())
        chain.append(SkillToolPolicyMiddleware())
    # Optional MCP auto-promote by routing_hints (before model)
    if not is_subagent:
        try:
            from deerflow.mcp.config import get_mcp_config
            from deerflow.mcp.routing import McpRoutingMiddleware

            mcp_cfg = get_mcp_config()
            if mcp_cfg.get("servers") or mcp_cfg.get("routing_hints"):
                chain.append(McpRoutingMiddleware())
        except Exception:  # noqa: BLE001
            pass
    if not is_subagent:
        chain.append(TitleMiddleware())
    chain.append(SystemMessageCoalescingMiddleware())
    if not is_subagent:
        chain.append(SubagentLimitMiddleware())
    chain.append(TerminalResponseMiddleware())
    if cfg.clarifications.enabled and not is_subagent:
        # LAST on lead agent: intercept ask_clarification → interrupt
        chain.append(ClarificationMiddleware())
    return chain
