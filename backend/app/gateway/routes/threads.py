"""Thread CRUD + SSE run streaming + Phase C extras (artifacts/goal/compact/resume)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from app.gateway.auth.deps import resolve_user_id
from app.gateway.run_manager import resume_agent_run, stream_agent_run
from app.gateway.stream_bridge import bridge_events
from deerflow.persistence import threads as thread_store
from deerflow.persistence.paths import thread_user_data_dir

router = APIRouter(prefix="/api/threads", tags=["threads"])


class CreateThreadRequest(BaseModel):
    title: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    user_id: str | None = None


class StreamRunRequest(BaseModel):
    message: str
    model_name: str | None = None
    thinking_enabled: bool = False
    user_id: str | None = None
    run_id: str | None = None


class GoalRequest(BaseModel):
    goal: str | None = None
    user_id: str | None = None


class CompactRequest(BaseModel):
    user_id: str | None = None
    keep_last: int = 12


class ResumeRequest(BaseModel):
    answer: Any = None
    text: str | None = None
    option_id: str | None = None
    form_values: dict[str, Any] | None = None
    model_name: str | None = None
    thinking_enabled: bool = False
    user_id: str | None = None


def _uid(request: Request, explicit: str | None = None) -> str:
    return resolve_user_id(request, explicit=explicit)


def _list_artifacts(thread_id: str, user_id: str) -> list[dict[str, Any]]:
    root = thread_user_data_dir(thread_id, user_id) / "outputs"
    items: list[dict[str, Any]] = []
    if not root.exists():
        return items
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        try:
            size = path.stat().st_size
        except OSError:
            size = None
        items.append(
            {
                "name": path.name,
                "path": f"/mnt/user-data/outputs/{rel}",
                "relative_path": rel,
                "size": size,
            }
        )
    return items


def _extract_todos(meta: dict[str, Any], messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(meta.get("todos"), list):
        return list(meta["todos"])
    md = meta.get("metadata") or {}
    if isinstance(md, dict) and isinstance(md.get("todos"), list):
        return list(md["todos"])
    # Scan recent assistant payloads for todo-like structures
    for msg in reversed(messages[-30:]):
        extra = msg.get("additional_kwargs") or {}
        if isinstance(extra, dict) and isinstance(extra.get("todos"), list):
            return list(extra["todos"])
    return []


@router.get("")
async def list_threads(request: Request, user_id: str | None = Query(default=None)) -> dict:
    uid = _uid(request, user_id)
    threads = thread_store.list_threads(uid)
    # Normalize id field for frontend
    normalized = []
    for t in threads:
        item = dict(t)
        item.setdefault("id", item.get("thread_id"))
        normalized.append(item)
    return {"threads": normalized}


@router.post("")
async def create_thread(request: Request, body: CreateThreadRequest) -> dict:
    uid = _uid(request, body.user_id)
    meta = thread_store.create_thread(title=body.title, user_id=uid, metadata=body.metadata)
    meta = dict(meta)
    meta.setdefault("id", meta.get("thread_id"))
    return meta


@router.get("/{thread_id}")
async def get_thread(
    thread_id: str,
    request: Request,
    user_id: str | None = Query(default=None),
) -> dict:
    uid = _uid(request, user_id)
    meta = thread_store.get_thread(thread_id, uid)
    if meta is None:
        raise HTTPException(status_code=404, detail="thread not found")
    messages = thread_store.load_messages(thread_id, uid)
    artifacts = _list_artifacts(thread_id, uid)
    todos = _extract_todos(meta, messages)
    pending = meta.get("pending_clarification")
    payload = {
        **meta,
        "id": meta.get("thread_id") or thread_id,
        "messages": messages,
        "artifacts": artifacts,
        "todos": todos,
        "goal": meta.get("goal"),
        "pending_clarification": pending,
    }
    return payload


@router.get("/{thread_id}/artifacts")
async def list_thread_artifacts(
    thread_id: str,
    request: Request,
    user_id: str | None = Query(default=None),
) -> dict:
    uid = _uid(request, user_id)
    meta = thread_store.get_thread(thread_id, uid)
    if meta is None:
        raise HTTPException(status_code=404, detail="thread not found")
    return {"thread_id": thread_id, "artifacts": _list_artifacts(thread_id, uid)}


@router.put("/{thread_id}/goal")
async def set_thread_goal(thread_id: str, request: Request, body: GoalRequest) -> dict:
    uid = _uid(request, body.user_id)
    meta = thread_store.get_thread(thread_id, uid)
    if meta is None:
        raise HTTPException(status_code=404, detail="thread not found")
    goal = body.goal.strip() if isinstance(body.goal, str) else body.goal
    updated = thread_store.update_thread_meta(thread_id, user_id=uid, goal=goal or None)
    return {"thread_id": thread_id, "goal": updated.get("goal")}


@router.post("/{thread_id}/compact")
async def compact_thread(thread_id: str, request: Request, body: CompactRequest) -> dict:
    """Simple summarization stub — keep last N messages and store a summary on meta."""
    uid = _uid(request, body.user_id)
    meta = thread_store.get_thread(thread_id, uid)
    if meta is None:
        raise HTTPException(status_code=404, detail="thread not found")
    messages = thread_store.load_messages(thread_id, uid)
    keep = max(2, int(body.keep_last or 12))
    if len(messages) <= keep:
        return {
            "thread_id": thread_id,
            "compacted": False,
            "message_count": len(messages),
            "summary": meta.get("summary_text"),
        }
    dropped = messages[:-keep]
    kept = messages[-keep:]
    # Heuristic summary from dropped user/assistant text
    snippets: list[str] = []
    for msg in dropped:
        role = msg.get("type") or msg.get("role") or "unknown"
        content = msg.get("content")
        if not isinstance(content, str):
            content = str(content or "")
        content = content.strip().replace("\n", " ")
        if not content:
            continue
        snippets.append(f"{role}: {content[:160]}")
        if len(snippets) >= 12:
            break
    summary = "Compacted earlier turns:\n" + "\n".join(snippets)
    prior = meta.get("summary_text")
    if prior:
        summary = f"{prior}\n\n---\n\n{summary}"
    thread_store.save_messages(thread_id, kept, user_id=uid)
    thread_store.update_thread_meta(thread_id, user_id=uid, summary_text=summary)
    return {
        "thread_id": thread_id,
        "compacted": True,
        "dropped": len(dropped),
        "message_count": len(kept),
        "summary": summary,
    }


@router.post("/{thread_id}/resume")
async def resume_thread(thread_id: str, request: Request, body: ResumeRequest) -> EventSourceResponse:
    uid = _uid(request, body.user_id)
    meta = thread_store.get_thread(thread_id, uid)
    if meta is None:
        raise HTTPException(status_code=404, detail="thread not found")
    pending = meta.get("pending_clarification")
    if not pending:
        raise HTTPException(status_code=400, detail="no pending clarification on this thread")

    answer: Any
    if body.answer is not None:
        answer = body.answer
    elif body.form_values is not None:
        answer = body.form_values
    elif body.option_id is not None:
        answer = {"option_id": body.option_id, "text": body.text}
    elif body.text is not None:
        answer = body.text
    else:
        raise HTTPException(status_code=400, detail="answer, text, option_id, or form_values required")

    async def event_generator():
        async for sse in bridge_events(
            resume_agent_run(
                thread_id=thread_id,
                answer=answer,
                user_id=uid,
                model_name=body.model_name,
                thinking_enabled=body.thinking_enabled,
            )
        ):
            yield sse

    return EventSourceResponse(event_generator())


@router.post("/{thread_id}/runs/stream")
async def stream_run(thread_id: str, request: Request, body: StreamRunRequest) -> EventSourceResponse:
    uid = _uid(request, body.user_id)
    meta = thread_store.get_thread(thread_id, uid)
    if meta is None:
        raise HTTPException(status_code=404, detail="thread not found")
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="message is required")

    async def event_generator():
        async for sse in bridge_events(
            stream_agent_run(
                thread_id=thread_id,
                message=body.message,
                user_id=uid,
                model_name=body.model_name,
                thinking_enabled=body.thinking_enabled,
                run_id=body.run_id,
            )
        ):
            yield sse

    return EventSourceResponse(event_generator())
