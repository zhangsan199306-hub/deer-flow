"""Model listing routes."""

from __future__ import annotations

from fastapi import APIRouter

from deerflow.models.factory import list_model_summaries

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
async def list_models() -> dict:
    return {"models": list_model_summaries()}
