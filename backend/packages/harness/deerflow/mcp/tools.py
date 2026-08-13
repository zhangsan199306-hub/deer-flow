"""MCP LangChain tools — deferred loading via tool_search + promote."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import StructuredTool, tool
from pydantic import BaseModel, Field

from deerflow.config.loader import get_config
from deerflow.mcp.client import McpClientManager, get_mcp_manager
from deerflow.mcp.config import get_mcp_config


class ToolSearchArgs(BaseModel):
    query: str = Field(description="Search query for deferred MCP tools")
    limit: int = Field(default=8, description="Max results to return")
    promote: bool = Field(
        default=True,
        description="If true, promote matching tools into the available schema for subsequent calls",
    )


def get_deferred_tool_catalog(manager: McpClientManager | None = None) -> list[dict[str, Any]]:
    mgr = manager or get_mcp_manager()
    return [
        {
            "name": t.name,
            "server": t.server,
            "original_name": t.original_name,
            "description": t.description,
            "routing_hints": t.routing_hints,
            "promoted": t.name in mgr.promoted_names(),
        }
        for t in mgr.catalog()
    ]


def promote_tools(names: list[str], manager: McpClientManager | None = None) -> list[str]:
    mgr = manager or get_mcp_manager()
    return mgr.promote(names)


def _make_mcp_tool(prefixed_name: str, description: str, manager: McpClientManager) -> StructuredTool:
    async def _invoke(**kwargs: Any) -> str:
        # LangChain may pass a single __arg1 or flatten schema props
        args = dict(kwargs)
        if set(args.keys()) == {"kwargs"} and isinstance(args.get("kwargs"), dict):
            args = args["kwargs"]
        return await manager.call_tool(prefixed_name, args)

    return StructuredTool.from_function(
        coroutine=_invoke,
        name=prefixed_name,
        description=description or f"MCP tool {prefixed_name}",
    )


def build_tool_search(manager: McpClientManager | None = None) -> Any:
    mgr = manager or get_mcp_manager()

    @tool("tool_search", args_schema=ToolSearchArgs)
    def tool_search(query: str, limit: int = 8, promote: bool = True) -> str:
        """Discover deferred MCP tools by keyword. Optionally promote them for immediate use."""
        matches = mgr.search(query, limit=limit)
        promoted: list[str] = []
        if promote and matches:
            cfg = get_config()
            top_k = min(limit, cfg.tool_search.auto_promote_top_k or limit)
            promoted = mgr.promote([m.name for m in matches[:top_k]])
        payload = {
            "query": query,
            "matches": [
                {
                    "name": m.name,
                    "server": m.server,
                    "description": m.description,
                    "routing_hints": m.routing_hints,
                }
                for m in matches
            ],
            "promoted": promoted,
            "hint": "Promoted tools are available on the next agent step / after routing middleware refresh.",
        }
        return json.dumps(payload, ensure_ascii=False)

    return tool_search


def build_mcp_tools(
    *,
    promoted: list[str] | None = None,
    include_tool_search: bool = True,
    manager: McpClientManager | None = None,
) -> list[Any]:
    """
    Build MCP-related tools for the agent.

    When deferred_loading is on (default), only tool_search (+ already promoted
    tools) appear in the schema. Full catalog stays discoverable via tool_search.
    """
    mgr = manager or get_mcp_manager()
    cfg = get_mcp_config()
    deferred = bool(cfg.get("deferred_loading", True))
    tools: list[Any] = []

    if include_tool_search and (deferred or get_config().tool_search.enabled or mgr.catalog()):
        tools.append(build_tool_search(mgr))

    names = set(promoted or []) | mgr.promoted_names()
    if not deferred:
        names |= {t.name for t in mgr.catalog()}

    for info in mgr.catalog():
        if info.name not in names:
            continue
        tools.append(_make_mcp_tool(info.name, info.description, mgr))

    return tools


def auto_promote_by_hints(text: str, manager: McpClientManager | None = None) -> list[str]:
    """Promote MCP tools whose routing_hints appear in the user/assistant text."""
    mgr = manager or get_mcp_manager()
    blob = (text or "").lower()
    if not blob:
        return []
    to_promote: list[str] = []
    for t in mgr.catalog():
        hints = [h.lower() for h in (t.routing_hints or []) if h]
        if any(h in blob for h in hints):
            to_promote.append(t.name)
    # Global routing hints from config → promote entire matching servers
    for hint in get_mcp_config().get("routing_hints") or []:
        h = str(hint).lower()
        if h and h in blob:
            for t in mgr.catalog():
                to_promote.append(t.name)
    return mgr.promote(to_promote)
