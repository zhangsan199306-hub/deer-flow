"""Sandbox abstract base types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionResult:
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    timed_out: bool = False

    def as_text(self) -> str:
        parts: list[str] = []
        if self.stdout:
            parts.append(self.stdout)
        if self.stderr:
            parts.append(f"[stderr]\n{self.stderr}")
        if self.timed_out:
            parts.append("[timed out]")
        parts.append(f"[exit_code={self.exit_code}]")
        return "\n".join(parts) if parts else f"[exit_code={self.exit_code}]"


@dataclass
class FileEntry:
    name: str
    path: str
    is_dir: bool
    size: int | None = None


class Sandbox(ABC):
    sandbox_id: str

    def __init__(self, sandbox_id: str) -> None:
        self.sandbox_id = sandbox_id

    @abstractmethod
    async def execute(self, command: str) -> ExecutionResult:
        ...

    @abstractmethod
    async def read_file(self, path: str) -> str:
        ...

    @abstractmethod
    async def write_file(self, path: str, content: str) -> None:
        ...

    @abstractmethod
    async def list_files(self, path: str) -> list[FileEntry]:
        ...

    @abstractmethod
    async def cleanup(self) -> None:
        ...

    async def str_replace(self, path: str, old_string: str, new_string: str) -> dict[str, Any]:
        content = await self.read_file(path)
        count = content.count(old_string)
        if count == 0:
            return {"ok": False, "error": "old_string not found", "replacements": 0}
        if count > 1:
            return {
                "ok": False,
                "error": f"old_string found {count} times; must be unique",
                "replacements": 0,
            }
        await self.write_file(path, content.replace(old_string, new_string, 1))
        return {"ok": True, "replacements": 1}
