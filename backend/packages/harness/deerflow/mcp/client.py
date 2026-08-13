"""MCP client manager — SSE/HTTP and stdio transports.

Uses the official `mcp` Python SDK when installed; otherwise keeps a structured
stub that still supports deferred catalog + tool_search wiring.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from dataclasses import dataclass, field
from typing import Any

from deerflow.mcp.config import get_mcp_config

logger = logging.getLogger(__name__)

try:
    from mcp import ClientSession, StdioServerParameters  # type: ignore
    from mcp.client.stdio import stdio_client  # type: ignore

    try:
        from mcp.client.sse import sse_client  # type: ignore
    except ImportError:  # pragma: no cover
        sse_client = None  # type: ignore
    try:
        from mcp.client.streamable_http import streamablehttp_client  # type: ignore
    except ImportError:  # pragma: no cover
        streamablehttp_client = None  # type: ignore

    MCP_SDK_AVAILABLE = True
except ImportError:  # pragma: no cover
    ClientSession = None  # type: ignore
    StdioServerParameters = None  # type: ignore
    stdio_client = None  # type: ignore
    sse_client = None  # type: ignore
    streamablehttp_client = None  # type: ignore
    MCP_SDK_AVAILABLE = False


@dataclass
class McpToolInfo:
    server: str
    name: str  # prefixed: <server>_<tool>
    original_name: str
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    routing_hints: list[str] = field(default_factory=list)


@dataclass
class McpServerStatus:
    name: str
    enabled: bool
    transport: str
    connected: bool = False
    error: str | None = None
    tool_count: int = 0


class McpClientManager:
    """Loads MCP server configs and maintains a deferred tool catalog."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._tools: dict[str, McpToolInfo] = {}
        self._servers: dict[str, McpServerStatus] = {}
        self._promoted: set[str] = set()
        self._loaded = False

    def reload(self) -> None:
        with self._lock:
            self._tools.clear()
            self._servers.clear()
            self._loaded = False
        self.ensure_loaded()

    def ensure_loaded(self) -> None:
        with self._lock:
            if self._loaded:
                return
            self._loaded = True
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop is not None and loop.is_running():
            # Sync call from inside a running loop — use stub catalog now;
            # callers in async context should use `await adiscover()`.
            self._load_stub_catalog()
            return
        try:
            asyncio.run(self._discover_all())
        except Exception as exc:  # noqa: BLE001
            logger.warning("MCP discover failed, using stub catalog: %s", exc)
            self._load_stub_catalog()

    async def adiscover(self) -> None:
        await self._discover_all()
        with self._lock:
            self._loaded = True

    async def _discover_all(self) -> None:
        cfg = get_mcp_config()
        servers = cfg.get("servers") or {}
        for name, entry in servers.items():
            if not isinstance(entry, dict):
                continue
            enabled = bool(entry.get("enabled", True))
            transport = str(entry.get("transport") or entry.get("type") or "stdio").lower()
            status = McpServerStatus(name=name, enabled=enabled, transport=transport)
            if not enabled:
                with self._lock:
                    self._servers[name] = status
                continue
            try:
                tools = await self._list_tools_for_server(name, entry)
                status.connected = True
                status.tool_count = len(tools)
                with self._lock:
                    self._servers[name] = status
                    for t in tools:
                        self._tools[t.name] = t
            except Exception as exc:  # noqa: BLE001
                logger.warning("MCP server %s discovery failed: %s", name, exc)
                status.error = str(exc)
                with self._lock:
                    self._servers[name] = status
                    # Still register stub placeholders so UI/config works
                    for stub in self._stub_tools_for(name, entry):
                        self._tools[stub.name] = stub
                        status.tool_count += 1

    def _load_stub_catalog(self) -> None:
        """Sync fallback when no event loop discovery is possible."""
        cfg = get_mcp_config()
        for name, entry in (cfg.get("servers") or {}).items():
            if not isinstance(entry, dict):
                continue
            enabled = bool(entry.get("enabled", True))
            transport = str(entry.get("transport") or entry.get("type") or "stdio").lower()
            status = McpServerStatus(name=name, enabled=enabled, transport=transport)
            stubs = self._stub_tools_for(name, entry) if enabled else []
            status.tool_count = len(stubs)
            status.connected = False
            status.error = None if enabled else "disabled"
            if enabled and not MCP_SDK_AVAILABLE:
                status.error = "mcp SDK not installed — using stub catalog"
            with self._lock:
                self._servers[name] = status
                for t in stubs:
                    self._tools[t.name] = t

    def _stub_tools_for(self, server: str, entry: dict[str, Any]) -> list[McpToolInfo]:
        hints = list(entry.get("routing_hints") or [])
        declared = entry.get("tools") or []
        tools: list[McpToolInfo] = []
        if isinstance(declared, list) and declared:
            for item in declared:
                if isinstance(item, str):
                    original = item
                    desc = ""
                    schema: dict[str, Any] = {"type": "object", "properties": {}}
                elif isinstance(item, dict):
                    original = str(item.get("name") or "tool")
                    desc = str(item.get("description") or "")
                    schema = dict(item.get("inputSchema") or item.get("input_schema") or {"type": "object"})
                else:
                    continue
                tools.append(
                    McpToolInfo(
                        server=server,
                        name=f"{server}_{original}",
                        original_name=original,
                        description=desc or f"MCP tool {original} from {server}",
                        input_schema=schema,
                        routing_hints=hints,
                    )
                )
        else:
            tools.append(
                McpToolInfo(
                    server=server,
                    name=f"{server}_ping",
                    original_name="ping",
                    description=f"Stub ping tool for MCP server `{server}` (install `mcp` SDK for live tools).",
                    input_schema={"type": "object", "properties": {}},
                    routing_hints=hints,
                )
            )
        return tools

    async def _list_tools_for_server(self, name: str, entry: dict[str, Any]) -> list[McpToolInfo]:
        if not MCP_SDK_AVAILABLE:
            return self._stub_tools_for(name, entry)

        transport = str(entry.get("transport") or entry.get("type") or "stdio").lower()
        hints = list(entry.get("routing_hints") or [])

        if transport in ("stdio", "std"):
            return await self._list_stdio(name, entry, hints)
        if transport in ("sse", "http", "streamable_http", "streamable-http"):
            return await self._list_http(name, entry, hints, transport)
        return self._stub_tools_for(name, entry)

    async def _list_stdio(
        self, name: str, entry: dict[str, Any], hints: list[str]
    ) -> list[McpToolInfo]:
        command = entry.get("command")
        if not command:
            raise ValueError(f"stdio server `{name}` requires command")
        args = list(entry.get("args") or [])
        env = entry.get("env")
        params = StdioServerParameters(
            command=str(command),
            args=[str(a) for a in args],
            env={str(k): str(v) for k, v in dict(env or {}).items()} or None,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                return [
                    McpToolInfo(
                        server=name,
                        name=f"{name}_{t.name}",
                        original_name=t.name,
                        description=getattr(t, "description", None) or "",
                        input_schema=dict(getattr(t, "inputSchema", None) or {"type": "object"}),
                        routing_hints=hints,
                    )
                    for t in (result.tools or [])
                ]

    async def _list_http(
        self,
        name: str,
        entry: dict[str, Any],
        hints: list[str],
        transport: str,
    ) -> list[McpToolInfo]:
        url = entry.get("url")
        if not url:
            raise ValueError(f"HTTP/SSE server `{name}` requires url")
        headers = entry.get("headers") or {}

        if transport == "sse" and sse_client is not None:
            async with sse_client(str(url), headers=dict(headers)) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    await session.initialize()
                    result = await session.list_tools()
                    return self._tools_from_sdk(name, result.tools or [], hints)

        if streamablehttp_client is not None:
            async with streamablehttp_client(str(url), headers=dict(headers)) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.list_tools()
                    return self._tools_from_sdk(name, result.tools or [], hints)

        # SDK partial — fall back to stub
        return self._stub_tools_for(name, entry)

    def _tools_from_sdk(self, name: str, tools: list[Any], hints: list[str]) -> list[McpToolInfo]:
        out: list[McpToolInfo] = []
        for t in tools:
            out.append(
                McpToolInfo(
                    server=name,
                    name=f"{name}_{t.name}",
                    original_name=t.name,
                    description=getattr(t, "description", None) or "",
                    input_schema=dict(getattr(t, "inputSchema", None) or {"type": "object"}),
                    routing_hints=hints,
                )
            )
        return out

    def catalog(self) -> list[McpToolInfo]:
        self.ensure_loaded()
        with self._lock:
            return list(self._tools.values())

    def server_statuses(self) -> list[McpServerStatus]:
        self.ensure_loaded()
        with self._lock:
            return list(self._servers.values())

    def search(self, query: str, *, limit: int = 8) -> list[McpToolInfo]:
        q = (query or "").strip().lower()
        tools = self.catalog()
        if not q:
            return tools[:limit]
        scored: list[tuple[int, McpToolInfo]] = []
        for t in tools:
            blob = " ".join(
                [
                    t.name,
                    t.original_name,
                    t.description,
                    t.server,
                    " ".join(t.routing_hints),
                ]
            ).lower()
            score = 0
            if q in t.name.lower() or q in t.original_name.lower():
                score += 10
            if q in t.server.lower():
                score += 5
            for token in q.split():
                if token in blob:
                    score += 2
            if score:
                scored.append((score, t))
        scored.sort(key=lambda x: (-x[0], x[1].name))
        return [t for _, t in scored[:limit]]

    def promote(self, names: list[str]) -> list[str]:
        catalog = {t.name: t for t in self.catalog()}
        promoted: list[str] = []
        with self._lock:
            for name in names:
                if name in catalog and name not in self._promoted:
                    self._promoted.add(name)
                    promoted.append(name)
                elif name in self._promoted:
                    promoted.append(name)
        return promoted

    def promoted_names(self) -> set[str]:
        with self._lock:
            return set(self._promoted)

    def get_tool(self, name: str) -> McpToolInfo | None:
        self.ensure_loaded()
        with self._lock:
            return self._tools.get(name)

    async def call_tool(self, prefixed_name: str, arguments: dict[str, Any] | None = None) -> str:
        info = self.get_tool(prefixed_name)
        if info is None:
            return f"Unknown MCP tool: {prefixed_name}"
        cfg = get_mcp_config()
        entry = (cfg.get("servers") or {}).get(info.server) or {}
        if not isinstance(entry, dict):
            return f"MCP server config missing: {info.server}"
        if not MCP_SDK_AVAILABLE:
            return (
                f"[mcp stub] Would call {info.server}.{info.original_name} "
                f"with args={arguments or {}}. Install the `mcp` package for live calls."
            )
        try:
            return await self._call_live(info, entry, arguments or {})
        except Exception as exc:  # noqa: BLE001
            logger.exception("MCP call failed: %s", prefixed_name)
            return f"MCP tool error ({prefixed_name}): {exc}"

    async def _call_live(
        self,
        info: McpToolInfo,
        entry: dict[str, Any],
        arguments: dict[str, Any],
    ) -> str:
        transport = str(entry.get("transport") or entry.get("type") or "stdio").lower()

        async def _invoke(session: Any) -> str:
            await session.initialize()
            result = await session.call_tool(info.original_name, arguments)
            parts: list[str] = []
            for block in getattr(result, "content", None) or []:
                text = getattr(block, "text", None)
                if text:
                    parts.append(str(text))
                else:
                    parts.append(str(block))
            return "\n".join(parts) if parts else str(result)

        if transport in ("stdio", "std"):
            params = StdioServerParameters(
                command=str(entry["command"]),
                args=[str(a) for a in list(entry.get("args") or [])],
                env={str(k): str(v) for k, v in dict(entry.get("env") or {}).items()} or None,
            )
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    return await _invoke(session)

        url = entry.get("url")
        headers = entry.get("headers") or {}
        if transport == "sse" and sse_client is not None:
            async with sse_client(str(url), headers=dict(headers)) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    return await _invoke(session)
        if streamablehttp_client is not None:
            async with streamablehttp_client(str(url), headers=dict(headers)) as (read, write, _):
                async with ClientSession(read, write) as session:
                    return await _invoke(session)
        return f"Unsupported MCP transport for live call: {transport}"


_manager: McpClientManager | None = None
_manager_lock = threading.Lock()


def get_mcp_manager() -> McpClientManager:
    global _manager
    with _manager_lock:
        if _manager is None:
            _manager = McpClientManager()
        return _manager
