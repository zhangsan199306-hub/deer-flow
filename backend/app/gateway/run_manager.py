"""Track agent runs and stream LangGraph events (incl. clarification interrupt/resume)."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, AsyncIterator

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.errors import GraphInterrupt
from langgraph.types import Command

from deerflow.agents.lead_agent.agent import make_lead_agent
from deerflow.persistence import threads as thread_store
from deerflow.persistence.paths import DEFAULT_USER_ID, thread_user_data_dir

logger = logging.getLogger(__name__)

def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()

@dataclass
class RunRecord:
    run_id: str
    thread_id: str
    user_id: str
    status: str = "pending"
    created_at: str = field(default_factory=_utcnow)
    error: str | None = None

class RunManager:
    """In-process run tracker (Phase A — single worker)."""

    def __init__(self) -> None:
        self._runs: dict[str, RunRecord] = {}
        self._lock = asyncio.Lock()

    async def create_run(self, thread_id: str, user_id: str) -> RunRecord:
        run_id = str(uuid.uuid4())
        record = RunRecord(run_id=run_id, thread_id=thread_id, user_id=user_id, status="running")
        async with self._lock:
            self._runs[run_id] = record
        return record

    async def get_run(self, run_id: str) -> RunRecord | None:
        return self._runs.get(run_id)

    async def finish_run(self, run_id: str, *, status: str = "completed", error: str | None = None) -> None:
        async with self._lock:
            record = self._runs.get(run_id)
            if record is None:
                return
            record.status = status
            record.error = error

run_manager = RunManager()

def _serialize_message(msg: Any) -> dict[str, Any]:
    return thread_store.message_to_dict(msg)

def _content_to_text(content: Any) -> str:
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

def _extract_interrupt_payload(exc_or_value: Any) -> dict[str, Any] | None:
    """Normalize GraphInterrupt / __interrupt__ payloads into a clarification dict."""
    if isinstance(exc_or_value, GraphInterrupt):
        args = getattr(exc_or_value, "args", ()) or ()
        if not args:
            return {"type": "clarification", "question": "Clarification required"}
        first = args[0]
        # Often a tuple/list of Interrupt objects
        if isinstance(first, (list, tuple)) and first:
            first = first[0]
        value = getattr(first, "value", first)
        if isinstance(value, dict):
            return value
        return {"type": "clarification", "question": str(value)}

    if isinstance(exc_or_value, dict):
        if exc_or_value.get("type") == "clarification":
            return exc_or_value
        interrupts = exc_or_value.get("__interrupt__")
        if interrupts:
            return _extract_interrupt_payload(GraphInterrupt(interrupts))
    return None

def _normalize_answer(answer: Any) -> str:
    if isinstance(answer, str):
        return answer
    return json.dumps(answer, ensure_ascii=False)

async def _stream_graph(
    *,
    graph: Any,
    input_state: Any,
    runnable_config: RunnableConfig,
    rid: str,
    thread_id: str,
    user_id: str,
    on_error: str = "yield",
) -> AsyncIterator[tuple[str, Any]]:
    collected: list[Any] = []
    try:
        async for item in graph.astream(
            input_state,
            config=runnable_config,
            stream_mode=["messages", "updates"],
        ):
            if isinstance(item, tuple) and len(item) == 2:
                mode, data = item
            else:
                mode, data = "updates", item

            if mode == "messages":
                if isinstance(data, tuple) and len(data) >= 1:
                    chunk = data[0]
                else:
                    chunk = data
                text = _content_to_text(getattr(chunk, "content", None))
                msg_type = getattr(chunk, "type", None)
                if text and msg_type in ("ai", "AIMessageChunk", None):
                    if getattr(chunk, "type", "") in ("AIMessageChunk", "ai") or chunk.__class__.__name__.endswith(
                        "Chunk"
                    ):
                        yield ("token", {"run_id": rid, "content": text})
                tool_calls = getattr(chunk, "tool_calls", None) or []
                if tool_calls:
                    yield ("tool_call", {"run_id": rid, "tool_calls": tool_calls})
                continue

            if mode == "updates" and isinstance(data, dict):
                # LangGraph may surface interrupts inside updates
                if "__interrupt__" in data:
                    payload = _extract_interrupt_payload({"__interrupt__": data["__interrupt__"]})
                    if payload:
                        thread_store.update_thread_meta(
                            thread_id,
                            user_id=user_id,
                            status="awaiting_clarification",
                            pending_clarification=payload,
                        )
                        await run_manager.finish_run(rid, status="interrupted")
                        yield ("clarification", {"run_id": rid, "artifact": payload})
                        yield (
                            "run_finished",
                            {
                                "run_id": rid,
                                "thread_id": thread_id,
                                "status": "awaiting_clarification",
                            },
                        )
                        return

                for node_name, update in data.items():
                    if node_name == "__interrupt__":
                        continue
                    if not isinstance(update, dict):
                        continue
                    # Persist todos / goal / artifacts from state updates when present
                    meta_patch: dict[str, Any] = {}
                    if "todos" in update and isinstance(update.get("todos"), list):
                        meta_patch["todos"] = update["todos"]
                    if "goal" in update:
                        meta_patch["goal"] = update.get("goal")
                    if "artifacts" in update and isinstance(update.get("artifacts"), list):
                        meta_patch["artifacts"] = update["artifacts"]
                    if meta_patch:
                        try:
                            thread_store.update_thread_meta(thread_id, user_id=user_id, **meta_patch)
                        except KeyError:
                            pass

                    messages = update.get("messages") or []
                    for msg in messages:
                        collected.append(msg)
                        payload = _serialize_message(msg)
                        payload["node"] = node_name
                        if isinstance(msg, ToolMessage) or payload.get("type") == "tool":
                            # Clarification tool messages may carry artifact
                            artifact = getattr(msg, "artifact", None)
                            if isinstance(artifact, dict) and artifact.get("type") == "clarification":
                                yield ("clarification", {"run_id": rid, "artifact": artifact})
                            yield ("tool_result", {"run_id": rid, "message": payload})
                        elif isinstance(msg, AIMessage) or payload.get("type") == "ai":
                            yield ("message", {"run_id": rid, "message": payload})
                        else:
                            yield ("message", {"run_id": rid, "message": payload})
                yield ("values", {"run_id": rid, "updates": data})
        to_save = [
            thread_store.message_to_dict(m)
            for m in collected
            if getattr(m, "type", None) != "human"
        ]
        seen_ids: set[str] = set()
        unique: list[dict[str, Any]] = []
        for m in to_save:
            mid = m.get("id")
            if mid and mid in seen_ids:
                continue
            if mid:
                seen_ids.add(str(mid))
            unique.append(m)
        if unique:
            thread_store.append_messages(thread_id, unique, user_id=user_id)

        await run_manager.finish_run(rid, status="completed")
        thread_store.update_thread_meta(
            thread_id,
            user_id=user_id,
            status="idle",
            pending_clarification=None,
        )
        yield ("run_finished", {"run_id": rid, "thread_id": thread_id, "status": "completed"})
    except GraphInterrupt as exc:
        payload = _extract_interrupt_payload(exc) or {
            "type": "clarification",
            "question": "Clarification required",
        }
        thread_store.update_thread_meta(
            thread_id,
            user_id=user_id,
            status="awaiting_clarification",
            pending_clarification=payload,
        )
        # Persist any messages collected before interrupt
        to_save = [
            thread_store.message_to_dict(m)
            for m in collected
            if getattr(m, "type", None) != "human"
        ]
        if to_save:
            thread_store.append_messages(thread_id, to_save, user_id=user_id)
        await run_manager.finish_run(rid, status="interrupted")
        yield ("clarification", {"run_id": rid, "artifact": payload})
        yield (
            "run_finished",
            {"run_id": rid, "thread_id": thread_id, "status": "awaiting_clarification"},
        )
    except Exception as exc:  # noqa: BLE001
        if on_error == "raise":
            raise
        logger.exception("Agent run failed: %s", rid)
        await run_manager.finish_run(rid, status="error", error=str(exc))
        thread_store.update_thread_meta(thread_id, user_id=user_id, status="error")
        yield ("error", {"run_id": rid, "message": str(exc)})
        yield ("run_finished", {"run_id": rid, "thread_id": thread_id, "status": "error"})

async def stream_agent_run(
    *,
    thread_id: str,
    message: str,
    user_id: str = DEFAULT_USER_ID,
    model_name: str | None = None,
    thinking_enabled: bool = False,
    run_id: str | None = None,
) -> AsyncIterator[tuple[str, Any]]:
    """
    Run the lead agent and yield (event_name, payload) for SSE.

    Events:
      - run_started
      - token
      - message
      - tool_call / tool_result
      - clarification
      - values
      - error
      - run_finished
    """
    meta = thread_store.get_thread(thread_id, user_id)
    if meta is None:
        yield ("error", {"message": f"thread not found: {thread_id}"})
        return

    record = await run_manager.create_run(thread_id, user_id)
    rid = run_id or record.run_id
    if run_id and run_id != record.run_id:
        async with run_manager._lock:  # noqa: SLF001
            run_manager._runs.pop(record.run_id, None)
            record.run_id = run_id
            run_manager._runs[run_id] = record

    thread_store.update_thread_meta(thread_id, user_id=user_id, status="running")
    thread_user_data_dir(thread_id, user_id)

    yield (
        "run_started",
        {
            "run_id": rid,
            "thread_id": thread_id,
            "created_at": record.created_at,
        },
    )

    human = HumanMessage(content=message)
    thread_store.append_messages(
        thread_id,
        [thread_store.message_to_dict(human)],
        user_id=user_id,
    )

    if meta.get("title") in (None, "", "New conversation", "New chat"):
        title = message.strip().replace("\n", " ")[:72] or "New conversation"
        thread_store.update_thread_meta(thread_id, user_id=user_id, title=title)

    configurable: dict[str, Any] = {
        "thread_id": thread_id,
        "user_id": user_id,
        "run_id": rid,
        "model_name": model_name,
        "thinking_enabled": thinking_enabled,
    }
    runnable_config: RunnableConfig = {
        "configurable": configurable,
        "recursion_limit": 50,
    }

    graph = make_lead_agent(runnable_config)
    goal = meta.get("goal")
    input_state: dict[str, Any] = {
        "messages": [human],
        "thread_id": thread_id,
        "user_id": user_id,
        "thread_data": {
            "thread_id": thread_id,
            "user_id": user_id,
        },
        "artifacts": list(meta.get("artifacts") or []),
        "todos": list(meta.get("todos") or []),
        "uploaded_files": [],
        "viewed_images": [],
        "goal": goal,
        "promoted": list(meta.get("promoted") or []),
        "delegations": [],
        "skill_context": [],
        "summary_text": meta.get("summary_text"),
    }

    async for event in _stream_graph(
        graph=graph,
        input_state=input_state,
        runnable_config=runnable_config,
        rid=rid,
        thread_id=thread_id,
        user_id=user_id,
    ):
        yield event

async def resume_agent_run(
    *,
    thread_id: str,
    answer: Any,
    user_id: str = DEFAULT_USER_ID,
    model_name: str | None = None,
    thinking_enabled: bool = False,
) -> AsyncIterator[tuple[str, Any]]:
    """Resume after clarification interrupt, or fall back to appending the answer as a user turn."""
    meta = thread_store.get_thread(thread_id, user_id)
    if meta is None:
        yield ("error", {"message": f"thread not found: {thread_id}"})
        return

    pending = meta.get("pending_clarification")
    record = await run_manager.create_run(thread_id, user_id)
    rid = record.run_id
    answer_text = _normalize_answer(answer)

    thread_store.update_thread_meta(
        thread_id,
        user_id=user_id,
        status="running",
        pending_clarification=None,
    )
    thread_user_data_dir(thread_id, user_id)

    yield (
        "run_started",
        {
            "run_id": rid,
            "thread_id": thread_id,
            "created_at": record.created_at,
            "resumed": True,
        },
    )

    # Persist the human answer for UI history
    human = HumanMessage(content=answer_text)
    thread_store.append_messages(
        thread_id,
        [
            {
                **thread_store.message_to_dict(human),
                "additional_kwargs": {"clarification_answer": True, "pending": pending},
            }
        ],
        user_id=user_id,
    )

    configurable: dict[str, Any] = {
        "thread_id": thread_id,
        "user_id": user_id,
        "run_id": rid,
        "model_name": model_name,
        "thinking_enabled": thinking_enabled,
    }
    runnable_config: RunnableConfig = {
        "configurable": configurable,
        "recursion_limit": 50,
    }
    graph = make_lead_agent(runnable_config)

    # Prefer LangGraph Command(resume=...) when checkpoint supports it.
    try:
        async for event in _stream_graph(
            graph=graph,
            input_state=Command(resume=answer),
            runnable_config=runnable_config,
            rid=rid,
            thread_id=thread_id,
            user_id=user_id,
            on_error="raise",
        ):
            yield event
        return
    except Exception as exc:  # noqa: BLE001
        logger.warning("Command(resume) path failed (%s); falling back to re-run", exc)

    # MVP fallback: re-run agent with the clarification answer as the next user message
    input_state: dict[str, Any] = {
        "messages": [human],
        "thread_id": thread_id,
        "user_id": user_id,
        "thread_data": {"thread_id": thread_id, "user_id": user_id},
        "artifacts": list(meta.get("artifacts") or []),
        "todos": list(meta.get("todos") or []),
        "uploaded_files": [],
        "viewed_images": [],
        "goal": meta.get("goal"),
        "promoted": list(meta.get("promoted") or []),
        "delegations": [],
        "skill_context": [],
        "summary_text": meta.get("summary_text"),
        "context_extras": f"User answered clarification: {answer_text}",
    }
    async for event in _stream_graph(
        graph=graph,
        input_state=input_state,
        runnable_config=runnable_config,
        rid=rid,
        thread_id=thread_id,
        user_id=user_id,
    ):
        yield event
