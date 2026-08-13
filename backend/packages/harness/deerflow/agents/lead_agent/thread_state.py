"""ThreadState for the lead agent — messages plus artifacts/todos/etc."""

from __future__ import annotations

from typing import Annotated, Any, NotRequired

from langchain.agents import AgentState


def merge_artifacts(left: list[str] | None, right: list[str] | None) -> list[str]:
    """Deduplicate artifacts while preserving order (left then right)."""
    result: list[str] = []
    seen: set[str] = set()
    for item in (left or []) + (right or []):
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def merge_goal(left: str | None, right: str | None) -> str | None:
    """Keep the newest non-empty goal; empty string clears."""
    if right is None:
        return left
    if right == "":
        return None
    return right


def merge_delegations(
    left: list[dict[str, Any]] | None,
    right: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Append merge; same id keeps the newest entry (terminal status does not downgrade)."""
    by_id: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    terminal = {"completed", "failed", "cancelled", "error"}

    def _ingest(items: list[dict[str, Any]] | None) -> None:
        for item in items or []:
            item_id = str(item.get("id") or item.get("delegation_id") or len(order))
            existing = by_id.get(item_id)
            if existing is None:
                by_id[item_id] = dict(item)
                order.append(item_id)
                continue
            prev_status = str(existing.get("status") or "").lower()
            new_status = str(item.get("status") or "").lower()
            if prev_status in terminal and new_status not in terminal:
                merged = {**item, **existing}
                merged["status"] = existing.get("status")
                by_id[item_id] = merged
            else:
                by_id[item_id] = {**existing, **item}

    _ingest(left)
    _ingest(right)
    return [by_id[i] for i in order]


def merge_skill_context(
    left: list[dict[str, Any]] | None,
    right: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Deduplicate skill references by path."""
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in (left or []) + (right or []):
        key = str(item.get("path") or item.get("name") or id(item))
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def replace_list(left: Any, right: Any) -> Any:
    """Last-write-wins list reducer."""
    if right is None:
        return left
    return right


def replace_scalar(left: Any, right: Any) -> Any:
    if right is None:
        return left
    return right


class ThreadState(AgentState):
    """Lead agent state extending messages with thread-scoped fields."""

    sandbox: NotRequired[Any]
    thread_data: NotRequired[dict[str, Any]]
    thread_id: NotRequired[str]
    user_id: NotRequired[str]
    title: NotRequired[str]
    artifacts: Annotated[list[str], merge_artifacts]
    todos: Annotated[list[dict[str, Any]], replace_list]
    uploaded_files: Annotated[list[dict[str, Any]], replace_list]
    viewed_images: Annotated[list[dict[str, Any]], replace_list]
    goal: Annotated[str | None, merge_goal]
    promoted: Annotated[list[str], merge_artifacts]
    delegations: Annotated[list[dict[str, Any]], merge_delegations]
    skill_context: Annotated[list[dict[str, Any]], merge_skill_context]
    summary_text: NotRequired[str]
    subagent_counts: NotRequired[dict[str, int]]
    context_extras: NotRequired[str]
