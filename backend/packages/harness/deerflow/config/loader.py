"""Load config.yaml + .env with mtime-based hot reload."""

from __future__ import annotations

import os
import re
import threading
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from deerflow.config.schema import DeerFlowConfig

_ENV_VAR_PATTERN = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?")

_lock = threading.RLock()
_cached: DeerFlowConfig | None = None
_cached_mtime: float | None = None
_cached_path: Path | None = None
_env_loaded = False


def _project_root() -> Path:
    """Resolve repo root (parent of backend/)."""
    # deerflow/config/loader.py -> .../packages/harness/deerflow/config
    here = Path(__file__).resolve()
    # backend/packages/harness/deerflow/config -> 5 parents to backend, 6 to repo
    return here.parents[5]


def resolve_config_path(explicit: str | Path | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_path = os.environ.get("DEER_FLOW_CONFIG")
    if env_path:
        return Path(env_path).expanduser().resolve()
    root = _project_root()
    candidate = root / "config.yaml"
    if candidate.exists():
        return candidate
    example = root / "config.example.yaml"
    if example.exists():
        return example
    return candidate


def _ensure_env_loaded() -> None:
    global _env_loaded
    if _env_loaded:
        return
    root = _project_root()
    env_file = root / ".env"
    if env_file.exists():
        load_dotenv(env_file, override=False)
    else:
        load_dotenv(override=False)
    _env_loaded = True


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):

        def repl(match: re.Match[str]) -> str:
            return os.environ.get(match.group(1), "")

        return _ENV_VAR_PATTERN.sub(repl, value)
    if isinstance(value, list):
        return [_expand_env(v) for v in value]
    if isinstance(value, dict):
        return {k: _expand_env(v) for k, v in value.items()}
    return value


def _load_raw(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"config root must be a mapping: {path}")
    return _expand_env(data)


def get_config(*, force_reload: bool = False, config_path: str | Path | None = None) -> DeerFlowConfig:
    """Return validated config, reloading when the yaml mtime changes."""
    global _cached, _cached_mtime, _cached_path

    _ensure_env_loaded()
    path = resolve_config_path(config_path)

    with _lock:
        mtime = path.stat().st_mtime if path.exists() else None
        if (
            not force_reload
            and _cached is not None
            and _cached_path == path
            and _cached_mtime == mtime
        ):
            return _cached

        raw = _load_raw(path)
        config = DeerFlowConfig.model_validate(raw)
        _cached = config
        _cached_mtime = mtime
        _cached_path = path
        return config


def reload_config(config_path: str | Path | None = None) -> DeerFlowConfig:
    return get_config(force_reload=True, config_path=config_path)
