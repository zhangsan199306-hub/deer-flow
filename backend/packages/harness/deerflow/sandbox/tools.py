"""LangChain tools wrapping Sandbox file/command operations + Phase B tools."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import StructuredTool, tool

from deerflow.persistence.paths import DEFAULT_USER_ID, VIRTUAL_USER_DATA_ROOT
from deerflow.sandbox.provider import get_sandbox_for_thread


def _normalize_path(path: str) -> str:
    path = path.strip() or VIRTUAL_USER_DATA_ROOT + "/workspace"
    if path.startswith("/mnt/user-data") or path.startswith("user-data/"):
        return path
    # Treat bare relative paths as workspace-relative
    if not path.startswith("/"):
        return f"{VIRTUAL_USER_DATA_ROOT}/workspace/{path}"
    return path


def build_sandbox_tools(*, thread_id: str, user_id: str = DEFAULT_USER_ID) -> list[StructuredTool]:
    """Build sandbox tools closed over a fixed thread/user context."""

    sandbox = get_sandbox_for_thread(thread_id, user_id=user_id)

    @tool("bash")
    async def bash(command: str) -> str:
        """Execute a shell command in the thread workspace. Returns stdout/stderr and exit code."""
        result = await sandbox.execute(command)
        return result.as_text()

    @tool("read_file")
    async def read_file(path: str, offset: int = 0, limit: int | None = None) -> str:
        """Read a text file. Paths under /mnt/user-data/{uploads,workspace,outputs}. Optional offset/limit are line-based."""
        content = await sandbox.read_file(_normalize_path(path))
        if offset or limit is not None:
            lines = content.splitlines()
            start = max(offset, 0)
            end = start + limit if limit is not None else None
            return "\n".join(lines[start:end])
        return content

    @tool("write_file")
    async def write_file(path: str, content: str) -> str:
        """Write (overwrite) a text file under /mnt/user-data/workspace or outputs."""
        target = _normalize_path(path)
        await sandbox.write_file(target, content)
        return f"Wrote {len(content)} chars to {target}"

    @tool("str_replace")
    async def str_replace(path: str, old_string: str, new_string: str) -> str:
        """Replace an exact unique occurrence of old_string with new_string in a file."""
        target = _normalize_path(path)
        result = await sandbox.str_replace(target, old_string, new_string)
        if not result.get("ok"):
            return f"Error: {result.get('error')}"
        return f"Replaced 1 occurrence in {target}"

    @tool("ls")
    async def ls(path: str = f"{VIRTUAL_USER_DATA_ROOT}/workspace") -> str:
        """List directory contents under /mnt/user-data/..."""
        entries = await sandbox.list_files(_normalize_path(path))
        if not entries:
            return "(empty)"
        lines = []
        for e in entries:
            kind = "dir" if e.is_dir else "file"
            size = "" if e.size is None else f" {e.size}B"
            lines.append(f"{kind}\t{e.name}{size}\t{e.path}")
        return "\n".join(lines)

    return [bash, read_file, write_file, str_replace, ls]


def get_available_tools(
    *,
    thread_id: str,
    user_id: str = DEFAULT_USER_ID,
    is_subagent: bool = False,
    model_name: str | None = None,
    thinking_enabled: bool = False,
) -> list[Any]:
    """Sandbox + community + skills + clarification + task (lead only)."""
    parent_thread = str(thread_id).split("::sub::", 1)[0]
    tools: list[Any] = list(build_sandbox_tools(thread_id=parent_thread, user_id=user_id))

    from deerflow.community.web_fetch import web_fetch
    from deerflow.community.web_search import web_search

    tools.extend([web_search, web_fetch])

    from deerflow.agents.middlewares.clarification import ask_clarification
    from deerflow.skills.tools import describe_skill

    tools.extend([describe_skill, ask_clarification])

    if not is_subagent:
        from deerflow.subagents.tools import build_task_tool

        tools.append(
            build_task_tool(
                thread_id=parent_thread,
                user_id=user_id,
                model_name=model_name,
                thinking_enabled=thinking_enabled,
            )
        )

    # Deferred MCP tools: tool_search (+ any promoted) — not the full catalog in schema
    try:
        from deerflow.mcp.tools import build_mcp_tools

        tools.extend(build_mcp_tools(include_tool_search=not is_subagent))
    except Exception:  # noqa: BLE001
        pass

    return tools
