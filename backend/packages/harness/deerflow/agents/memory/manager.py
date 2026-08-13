"""JSON long-term memory under DEER_FLOW_HOME/users/{user_id}/memory/."""

from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from deerflow.config.loader import get_config
from deerflow.persistence.paths import DEFAULT_USER_ID, user_dir

logger = logging.getLogger(__name__)

FACTS_FILENAME = "facts.json"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def memory_dir(user_id: str = DEFAULT_USER_ID) -> Path:
    path = user_dir(user_id) / "memory"
    path.mkdir(parents=True, exist_ok=True)
    return path


class MemoryManager:
    """Local JSON fact store with optional LLM extraction."""

    def __init__(self, user_id: str = DEFAULT_USER_ID) -> None:
        self.user_id = user_id
        self.path = memory_dir(user_id) / FACTS_FILENAME

    def _load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
        if isinstance(data, dict):
            facts = data.get("facts") or []
        elif isinstance(data, list):
            facts = data
        else:
            facts = []
        return [f for f in facts if isinstance(f, dict)]

    def _save(self, facts: list[dict[str, Any]]) -> None:
        cfg = get_config().memory
        if len(facts) > cfg.max_facts:
            facts = facts[-cfg.max_facts :]
        tmp = self.path.with_suffix(".tmp")
        payload = {"facts": facts, "updated_at": _utcnow()}
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def list_facts(self) -> list[dict[str, Any]]:
        return self._load()

    def get(self, fact_id: str) -> dict[str, Any] | None:
        for fact in self._load():
            if str(fact.get("id")) == fact_id:
                return fact
        return None

    def add_fact(
        self,
        content: str,
        *,
        category: str = "general",
        metadata: dict[str, Any] | None = None,
        fact_id: str | None = None,
    ) -> dict[str, Any]:
        facts = self._load()
        item = {
            "id": fact_id or str(uuid.uuid4()),
            "content": content.strip(),
            "category": category,
            "metadata": metadata or {},
            "created_at": _utcnow(),
            "updated_at": _utcnow(),
        }
        facts.append(item)
        self._save(facts)
        return item

    def upsert_fact(
        self,
        fact_id: str,
        *,
        content: str | None = None,
        category: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        facts = self._load()
        for i, fact in enumerate(facts):
            if str(fact.get("id")) != fact_id:
                continue
            if content is not None:
                fact["content"] = content.strip()
            if category is not None:
                fact["category"] = category
            if metadata is not None:
                fact["metadata"] = metadata
            fact["updated_at"] = _utcnow()
            facts[i] = fact
            self._save(facts)
            return fact
        return None

    def delete_fact(self, fact_id: str) -> bool:
        facts = self._load()
        new_facts = [f for f in facts if str(f.get("id")) != fact_id]
        if len(new_facts) == len(facts):
            return False
        self._save(new_facts)
        return True

    def get_context(self, *, token_budget: int | None = None) -> str:
        cfg = get_config().memory
        budget = token_budget if token_budget is not None else cfg.injection_token_budget
        # Rough char budget (~4 chars/token)
        char_budget = max(budget * 4, 200)
        lines: list[str] = []
        used = 0
        for fact in reversed(self._load()):
            line = f"- ({fact.get('category', 'general')}) {fact.get('content', '')}".strip()
            if used + len(line) + 1 > char_budget:
                break
            lines.append(line)
            used += len(line) + 1
        lines.reverse()
        return "\n".join(lines)

    async def extract_from_messages(self, messages: list[BaseMessage] | list[Any]) -> list[dict[str, Any]]:
        """Extract durable facts with a small LLM call (best-effort)."""
        cfg = get_config().memory
        if not cfg.enabled:
            return []

        snippets: list[str] = []
        for msg in messages[-12:]:
            role = getattr(msg, "type", None) or msg.__class__.__name__
            if isinstance(msg, (HumanMessage, AIMessage)) or role in ("human", "ai"):
                content = getattr(msg, "content", "")
                text = content if isinstance(content, str) else str(content)
                text = text.strip()
                if text:
                    snippets.append(f"{role}: {text[:800]}")
        if not snippets:
            return []

        transcript = "\n".join(snippets)
        prompt = (
            "Extract up to 5 durable user facts/preferences from this conversation. "
            "Return ONLY a JSON array of objects with keys content, category. "
            "If none, return [].\n\n"
            f"{transcript}"
        )
        try:
            from deerflow.models.factory import create_chat_model

            model = create_chat_model(None, temperature=0)
            # Prefer a cheap model if configured
            cfg_models = get_config().models
            mini = next((m.name for m in cfg_models if "mini" in m.name.lower()), None)
            if mini:
                model = create_chat_model(mini, temperature=0)
            result = await model.ainvoke([HumanMessage(content=prompt)])
            raw = result.content if isinstance(result.content, str) else str(result.content)
            facts_payload = _parse_json_array(raw)
        except Exception:  # noqa: BLE001
            logger.debug("LLM memory extraction failed; skipping", exc_info=True)
            return []

        created: list[dict[str, Any]] = []
        existing = {str(f.get("content", "")).strip().lower() for f in self._load()}
        for item in facts_payload:
            if not isinstance(item, dict):
                continue
            content = str(item.get("content") or "").strip()
            if not content or content.lower() in existing:
                continue
            category = str(item.get("category") or "general")
            created.append(self.add_fact(content, category=category))
            existing.add(content.lower())
        return created


def _parse_json_array(raw: str) -> list[Any]:
    raw = raw.strip()
    try:
        data = json.loads(raw)
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        match = re.search(r"\[[\s\S]*\]", raw)
        if not match:
            return []
        try:
            data = json.loads(match.group(0))
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []
