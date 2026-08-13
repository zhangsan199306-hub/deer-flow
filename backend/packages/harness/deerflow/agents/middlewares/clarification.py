"""Clarification tool + middleware (must be last in the chain)."""

from __future__ import annotations

import json
from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import interrupt
from pydantic import BaseModel, Field


class ClarificationOption(BaseModel):
    id: str
    label: str


class AskClarificationArgs(BaseModel):
    question: str = Field(description="Clarifying question to show the user")
    options: list[ClarificationOption] | None = Field(
        default=None,
        description="Optional multiple-choice options",
    )
    allow_free_text: bool = Field(default=True, description="Whether free-text answers are allowed")
    form_schema: dict[str, Any] | None = Field(
        default=None,
        description="Optional simple form schema (JSON object)",
    )


@tool("ask_clarification", args_schema=AskClarificationArgs)
def ask_clarification(
    question: str,
    options: list[dict[str, str]] | None = None,
    allow_free_text: bool = True,
    form_schema: dict[str, Any] | None = None,
) -> str:
    """Ask the user a clarifying question before continuing. Prefer choices/forms over open essays."""
    # Middleware intercepts and interrupts; this body is a fallback.
    payload = {
        "question": question,
        "options": options or [],
        "allow_free_text": allow_free_text,
        "form_schema": form_schema,
    }
    return json.dumps(payload, ensure_ascii=False)


class ClarificationMiddleware(AgentMiddleware[AgentState]):
    """Intercept ask_clarification → LangGraph interrupt with clarification artifact."""

    def wrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        call = request.tool_call or {}
        if call.get("name") != "ask_clarification":
            return handler(request)
        args = dict(call.get("args") or {})
        artifact = {
            "type": "clarification",
            "question": args.get("question"),
            "options": args.get("options") or [],
            "allow_free_text": args.get("allow_free_text", True),
            "form_schema": args.get("form_schema"),
            "tool_call_id": call.get("id"),
        }
        answer = interrupt(artifact)
        content = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
        return ToolMessage(
            content=content,
            tool_call_id=str(call.get("id") or ""),
            name="ask_clarification",
            artifact=artifact,
        )

    async def awrap_tool_call(self, request: ToolCallRequest, handler):  # type: ignore[no-untyped-def]
        call = request.tool_call or {}
        if call.get("name") != "ask_clarification":
            return await handler(request)
        args = dict(call.get("args") or {})
        artifact = {
            "type": "clarification",
            "question": args.get("question"),
            "options": args.get("options") or [],
            "allow_free_text": args.get("allow_free_text", True),
            "form_schema": args.get("form_schema"),
            "tool_call_id": call.get("id"),
        }
        answer = interrupt(artifact)
        content = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
        return ToolMessage(
            content=content,
            tool_call_id=str(call.get("id") or ""),
            name="ask_clarification",
            artifact=artifact,
        )
