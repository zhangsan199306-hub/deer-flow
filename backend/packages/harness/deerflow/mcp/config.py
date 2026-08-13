"""Read/write MCP section of extensions_config.json."""

from __future__ import annotations

from typing import Any

from deerflow.skills.loader import load_extensions_config, save_extensions_config


def get_mcp_config() -> dict[str, Any]:
    ext = load_extensions_config()
    mcp = ext.get("mcp") or {}
    if not isinstance(mcp, dict):
        mcp = {}
    servers = mcp.get("servers") or {}
    if not isinstance(servers, dict):
        servers = {}
    return {
        "servers": servers,
        "deferred_loading": bool(mcp.get("deferred_loading", True)),
        "routing_hints": list(mcp.get("routing_hints") or []),
    }


def set_mcp_config(data: dict[str, Any]) -> dict[str, Any]:
    ext = load_extensions_config()
    current = get_mcp_config()
    servers = data.get("servers", current["servers"])
    if not isinstance(servers, dict):
        raise ValueError("mcp.servers must be an object")
    updated = {
        "servers": servers,
        "deferred_loading": bool(data.get("deferred_loading", current["deferred_loading"])),
        "routing_hints": list(data.get("routing_hints", current["routing_hints"]) or []),
    }
    ext["mcp"] = updated
    save_extensions_config(ext)
    return updated


def list_server_summaries() -> list[dict[str, Any]]:
    cfg = get_mcp_config()
    items: list[dict[str, Any]] = []
    for name, entry in (cfg.get("servers") or {}).items():
        if not isinstance(entry, dict):
            entry = {}
        transport = str(entry.get("transport") or entry.get("type") or "stdio")
        items.append(
            {
                "name": name,
                "enabled": bool(entry.get("enabled", True)),
                "transport": transport,
                "url": entry.get("url"),
                "command": entry.get("command"),
                "routing_hints": list(entry.get("routing_hints") or []),
                "description": entry.get("description") or "",
            }
        )
    return items
