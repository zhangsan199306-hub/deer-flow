"""MCP config + server status routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from deerflow.mcp.client import get_mcp_manager
from deerflow.mcp.config import get_mcp_config, list_server_summaries, set_mcp_config
from deerflow.mcp.tools import get_deferred_tool_catalog

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


class PatchMcpConfigRequest(BaseModel):
    servers: dict[str, Any] | None = None
    deferred_loading: bool | None = None
    routing_hints: list[str] | None = Field(default=None)


@router.get("/config")
async def read_mcp_config() -> dict:
    return get_mcp_config()


@router.patch("/config")
async def patch_mcp_config(body: PatchMcpConfigRequest) -> dict:
    current = get_mcp_config()
    payload = {
        "servers": body.servers if body.servers is not None else current["servers"],
        "deferred_loading": (
            body.deferred_loading if body.deferred_loading is not None else current["deferred_loading"]
        ),
        "routing_hints": (
            body.routing_hints if body.routing_hints is not None else current["routing_hints"]
        ),
    }
    try:
        updated = set_mcp_config(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    get_mcp_manager().reload()
    return updated


@router.get("/servers")
async def mcp_servers() -> dict:
    mgr = get_mcp_manager()
    statuses = {s.name: s for s in mgr.server_statuses()}
    servers = []
    for summary in list_server_summaries():
        st = statuses.get(summary["name"])
        servers.append(
            {
                **summary,
                "connected": bool(st.connected) if st else False,
                "error": st.error if st else None,
                "tool_count": st.tool_count if st else 0,
            }
        )
    return {
        "servers": servers,
        "tools": get_deferred_tool_catalog(mgr),
        "sdk_available": __import__("deerflow.mcp.client", fromlist=["MCP_SDK_AVAILABLE"]).MCP_SDK_AVAILABLE,
    }
