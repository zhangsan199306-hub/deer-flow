"""Skill discovery, progressive metadata, and extensions_config toggles."""

from __future__ import annotations

import json
import logging
import re
import threading
from pathlib import Path
from typing import Any

import yaml

from deerflow.config.loader import get_config, resolve_config_path
from deerflow.persistence.paths import get_deer_flow_home

logger = logging.getLogger(__name__)

_lock = threading.RLock()
_cache: list[dict[str, Any]] | None = None
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.DOTALL)


def extensions_config_path() -> Path:
    return get_deer_flow_home() / "extensions_config.json"


def load_extensions_config() -> dict[str, Any]:
    path = extensions_config_path()
    if not path.exists():
        return {"skills": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"skills": {}}
    if not isinstance(data, dict):
        return {"skills": {}}
    data.setdefault("skills", {})
    return data


def save_extensions_config(data: dict[str, Any]) -> None:
    path = extensions_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def is_skill_enabled(name: str) -> bool:
    ext = load_extensions_config()
    entry = (ext.get("skills") or {}).get(name)
    if entry is None:
        return True  # default enabled when not listed
    if isinstance(entry, bool):
        return entry
    if isinstance(entry, dict):
        return bool(entry.get("enabled", True))
    return True


def set_skill_enabled(name: str, enabled: bool) -> dict[str, Any]:
    ext = load_extensions_config()
    skills = dict(ext.get("skills") or {})
    current = skills.get(name)
    if isinstance(current, dict):
        current = {**current, "enabled": enabled}
    else:
        current = {"enabled": enabled}
    skills[name] = current
    ext["skills"] = skills
    save_extensions_config(ext)
    return {"name": name, "enabled": enabled}


def _resolve_skill_roots() -> list[Path]:
    # config.yaml lives at repo root; skills paths are relative to that root
    root = resolve_config_path().parent
    paths: list[Path] = []
    for raw in get_config().skills.paths:
        p = Path(raw)
        if not p.is_absolute():
            p = (root / p).resolve()
        paths.append(p)
        p.mkdir(parents=True, exist_ok=True)
    return paths


def _parse_skill_md(path: Path) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    meta: dict[str, Any] = {}
    body = text
    match = FRONTMATTER_RE.match(text)
    if match:
        try:
            loaded = yaml.safe_load(match.group(1)) or {}
            if isinstance(loaded, dict):
                meta = loaded
        except yaml.YAMLError:
            meta = {}
        body = text[match.end() :]
    name = str(meta.get("name") or path.parent.name)
    description = str(meta.get("description") or "").strip()
    if not description:
        # first non-empty markdown line as fallback
        for line in body.splitlines():
            line = line.strip().lstrip("#").strip()
            if line:
                description = line[:200]
                break
    return {
        "name": name,
        "description": description,
        "path": str(path),
        "dir": str(path.parent),
        "body": body.strip(),
        "metadata": meta,
        "enabled": is_skill_enabled(name),
    }


def discover_skills(*, force: bool = False) -> list[dict[str, Any]]:
    global _cache
    with _lock:
        if _cache is not None and not force:
            # refresh enabled flags
            return [{**s, "enabled": is_skill_enabled(s["name"])} for s in _cache]
        skills: list[dict[str, Any]] = []
        seen: set[str] = set()
        for root in _resolve_skill_roots():
            if not root.exists():
                continue
            for skill_md in sorted(root.glob("*/SKILL.md")):
                parsed = _parse_skill_md(skill_md)
                if not parsed:
                    continue
                if parsed["name"] in seen:
                    continue
                seen.add(parsed["name"])
                skills.append(parsed)
        _cache = skills
        return [{**s, "enabled": is_skill_enabled(s["name"])} for s in skills]


def reload_skills() -> list[dict[str, Any]]:
    return discover_skills(force=True)


def list_skill_metadata(*, enabled_only: bool = False) -> list[dict[str, Any]]:
    """Progressive-loading metadata (no full body)."""
    items = []
    for skill in discover_skills():
        if enabled_only and not skill.get("enabled", True):
            continue
        items.append(
            {
                "name": skill["name"],
                "description": skill.get("description") or "",
                "path": skill.get("path"),
                "enabled": skill.get("enabled", True),
            }
        )
    return items


def get_skill(name: str) -> dict[str, Any] | None:
    for skill in discover_skills():
        if skill["name"] == name:
            return skill
    return None


def describe_skill_content(name: str) -> str:
    skill = get_skill(name)
    if skill is None:
        return f"Skill `{name}` not found."
    if not skill.get("enabled", True):
        return f"Skill `{name}` is disabled."
    return skill.get("body") or skill.get("description") or f"Skill `{name}` has no body."


def format_skills_for_prompt(*, enabled_only: bool = True) -> str:
    skills = list_skill_metadata(enabled_only=enabled_only)
    if not skills:
        return "No skills are currently available."
    lines = [
        "Available skills (progressive loading — call describe_skill for full instructions):",
    ]
    for skill in skills:
        lines.append(f"- /{skill['name']}: {skill['description']}")
    lines.append(
        "Activate with `/skill-name` in the user message, or call describe_skill when relevant."
    )
    return "\n".join(lines)
