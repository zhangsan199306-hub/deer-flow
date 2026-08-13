"""Memory CRUD API — local JSON facts."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.gateway.auth.deps import resolve_user_id
from deerflow.agents.memory.manager import MemoryManager

router = APIRouter(prefix="/api/memory", tags=["memory"])


class CreateMemoryRequest(BaseModel):
    content: str
    category: str = "general"
    metadata: dict[str, Any] = Field(default_factory=dict)
    user_id: str | None = None


class UpdateMemoryRequest(BaseModel):
    content: str | None = None
    category: str | None = None
    metadata: dict[str, Any] | None = None
    user_id: str | None = None


@router.get("")
async def list_memory(request: Request, user_id: str | None = Query(default=None)) -> dict:
    uid = resolve_user_id(request, explicit=user_id)
    mgr = MemoryManager(user_id=uid)
    return {"facts": mgr.list_facts(), "user_id": uid}


@router.post("")
async def create_memory(request: Request, body: CreateMemoryRequest) -> dict:
    uid = resolve_user_id(request, explicit=body.user_id)
    if not body.content.strip():
        raise HTTPException(status_code=400, detail="content is required")
    mgr = MemoryManager(user_id=uid)
    fact = mgr.add_fact(body.content, category=body.category, metadata=body.metadata)
    return fact


@router.put("/{fact_id}")
async def update_memory(fact_id: str, request: Request, body: UpdateMemoryRequest) -> dict:
    uid = resolve_user_id(request, explicit=body.user_id)
    mgr = MemoryManager(user_id=uid)
    fact = mgr.upsert_fact(
        fact_id,
        content=body.content,
        category=body.category,
        metadata=body.metadata,
    )
    if fact is None:
        raise HTTPException(status_code=404, detail="memory fact not found")
    return fact


@router.delete("/{fact_id}")
async def delete_memory(
    fact_id: str,
    request: Request,
    user_id: str | None = Query(default=None),
) -> dict:
    uid = resolve_user_id(request, explicit=user_id)
    mgr = MemoryManager(user_id=uid)
    if not mgr.delete_fact(fact_id):
        raise HTTPException(status_code=404, detail="memory fact not found")
    return {"deleted": True, "id": fact_id}
