"""Skill tools for the lead agent."""

from __future__ import annotations

from langchain_core.tools import tool

from deerflow.skills.loader import describe_skill_content


@tool("describe_skill")
def describe_skill(name: str) -> str:
    """Load the full SKILL.md instructions for a skill by name (progressive disclosure)."""
    return describe_skill_content(name)
