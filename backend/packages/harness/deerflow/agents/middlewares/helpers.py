"""Shared helpers for DeerFlow agent middlewares."""

from __future__ import annotations

import re
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def message_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text") or ""))
            else:
                parts.append(str(block))
        return "".join(parts)
    return str(content)


def sanitize_text(text: str, *, redact_secrets: bool = True) -> str:
    cleaned = CONTROL_CHARS_RE.sub("", text or "")
    if redact_secrets:
        cleaned = re.sub(r"(?i)bearer\s+[a-z0-9\-._~+/]+=*", "Bearer ***", cleaned)
        cleaned = re.sub(
            r"(?i)(api[_-]?key|token|secret|password|authorization)\s*[:=]\s*['\"]?[^\s'\"]+",
            r"\1=***",
            cleaned,
        )
    return cleaned


def truncate_text(text: str, max_chars: int, *, label: str = "output") -> str:
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    keep = max(max_chars - 80, 0)
    head = keep * 3 // 4
    tail = keep - head
    omitted = len(text) - keep
    return (
        f"{text[:head]}\n\n...[{label} truncated, {omitted} chars omitted]...\n\n{text[-tail:]}"
        if tail > 0
        else f"{text[:keep]}\n\n...[{label} truncated, {omitted} chars omitted]..."
    )


def iter_messages(state: dict[str, Any] | Any) -> list[BaseMessage]:
    if isinstance(state, dict):
        messages = state.get("messages") or []
    else:
        messages = getattr(state, "get", lambda *_: None)("messages") or []
    return list(messages)


def latest_human_text(messages: list[BaseMessage]) -> str:
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage) or getattr(msg, "type", None) == "human":
            return message_text(getattr(msg, "content", ""))
    return ""


def coalesce_system_messages(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Merge consecutive SystemMessage blocks into one."""
    if not messages:
        return messages
    out: list[BaseMessage] = []
    buf: list[str] = []

    def flush() -> None:
        nonlocal buf
        if buf:
            out.append(SystemMessage(content="\n\n".join(buf)))
            buf = []

    for msg in messages:
        if isinstance(msg, SystemMessage) or getattr(msg, "type", None) == "system":
            buf.append(message_text(getattr(msg, "content", "")))
        else:
            flush()
            out.append(msg)
    flush()
    return out


def dangling_tool_placeholders(messages: list[BaseMessage]) -> list[ToolMessage]:
    """Create ToolMessage placeholders for unanswered tool_calls."""
    answered: set[str] = set()
    for msg in messages:
        if isinstance(msg, ToolMessage) or getattr(msg, "type", None) == "tool":
            tcid = getattr(msg, "tool_call_id", None)
            if tcid:
                answered.add(str(tcid))

    placeholders: list[ToolMessage] = []
    for msg in messages:
        if not (isinstance(msg, AIMessage) or getattr(msg, "type", None) == "ai"):
            continue
        for call in getattr(msg, "tool_calls", None) or []:
            if isinstance(call, dict):
                tcid = str(call.get("id") or "")
                name = str(call.get("name") or "tool")
            else:
                tcid = str(getattr(call, "id", "") or "")
                name = str(getattr(call, "name", "tool") or "tool")
            if tcid and tcid not in answered:
                placeholders.append(
                    ToolMessage(
                        content=f"[dangling tool call] `{name}` produced no result; continuing.",
                        tool_call_id=tcid,
                        name=name,
                    )
                )
                answered.add(tcid)
    return placeholders
