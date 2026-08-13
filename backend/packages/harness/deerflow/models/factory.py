"""Create chat models from DeerFlow config."""

from __future__ import annotations

import importlib
import os
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

from deerflow.config.loader import get_config
from deerflow.config.schema import ModelConfig


def _import_symbol(dotted: str) -> Any:
    """Import 'module.path:ClassName' or 'module.path.ClassName'."""
    if ":" in dotted:
        module_name, attr = dotted.split(":", 1)
    else:
        module_name, attr = dotted.rsplit(".", 1)
    module = importlib.import_module(module_name)
    return getattr(module, attr)


def _resolve_model_config(name: str | None) -> ModelConfig:
    config = get_config()
    if not config.models:
        raise ValueError("No models configured in config.yaml")
    if name is None:
        return config.models[0]
    for model in config.models:
        if model.name == name:
            return model
    raise KeyError(f"Unknown model: {name}")


def create_chat_model(
    model_name: str | None = None,
    *,
    thinking_enabled: bool = False,
    **overrides: Any,
) -> BaseChatModel:
    """Instantiate a chat model from config.yaml entry."""
    entry = _resolve_model_config(model_name)
    cls = _import_symbol(entry.use)

    kwargs: dict[str, Any] = {
        "model": entry.model,
        "temperature": entry.temperature,
    }
    if entry.api_key:
        kwargs["api_key"] = entry.api_key
    base_url = (entry.base_url or os.environ.get("OPENAI_BASE_URL") or "").strip()
    if base_url:
        kwargs["base_url"] = base_url
    if entry.max_tokens is not None:
        kwargs["max_tokens"] = entry.max_tokens

    # Pass through extra fields declared on the model config
    extras = entry.model_extra or {}
    for key, value in extras.items():
        if key not in kwargs and value is not None:
            kwargs[key] = value

    kwargs.update(overrides)

    # thinking_enabled reserved for providers that support reasoning kwargs
    if thinking_enabled and entry.supports_thinking:
        kwargs.setdefault("reasoning_effort", "medium")

    return cls(**kwargs)


def list_model_summaries() -> list[dict[str, Any]]:
    config = get_config()
    return [
        {
            "name": m.name,
            "display_name": m.display_name or m.name,
            "model": m.model,
            "supports_thinking": m.supports_thinking,
            "supports_vision": m.supports_vision,
        }
        for m in config.models
    ]
