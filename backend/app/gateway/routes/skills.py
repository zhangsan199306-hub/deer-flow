"""Skills API — list / enable-disable / reload."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from deerflow.skills.loader import (
    list_skill_metadata,
    reload_skills,
    set_skill_enabled,
)

router = APIRouter(prefix="/api/skills", tags=["skills"])


class PatchSkillRequest(BaseModel):
    enabled: bool = Field(description="Whether the skill is enabled")


@router.get("")
async def get_skills() -> dict:
    return {"skills": list_skill_metadata(enabled_only=False)}


@router.patch("/{name}")
async def patch_skill(name: str, body: PatchSkillRequest) -> dict:
    skills = {s["name"]: s for s in list_skill_metadata(enabled_only=False)}
    if name not in skills:
        raise HTTPException(status_code=404, detail=f"skill not found: {name}")
    return set_skill_enabled(name, body.enabled)


@router.post("/reload")
async def post_reload_skills() -> dict:
    skills = reload_skills()
    return {
        "reloaded": True,
        "count": len(skills),
        "skills": list_skill_metadata(enabled_only=False),
    }
