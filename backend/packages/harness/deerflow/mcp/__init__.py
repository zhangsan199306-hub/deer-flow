"""MCP integration — deferred tool discovery and client management."""

from deerflow.mcp.client import McpClientManager, get_mcp_manager
from deerflow.mcp.tools import build_mcp_tools, get_deferred_tool_catalog, promote_tools

__all__ = [
    "McpClientManager",
    "get_mcp_manager",
    "build_mcp_tools",
    "get_deferred_tool_catalog",
    "promote_tools",
]
