"""LocalExecutionSandbox — subprocess-based host execution."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from deerflow.config.loader import get_config
from deerflow.persistence.paths import (
    DEFAULT_USER_ID,
    VIRTUAL_USER_DATA_ROOT,
    ensure_within_thread,
    thread_user_data_dir,
    virtual_to_real,
)
from deerflow.sandbox.sandbox import ExecutionResult, FileEntry, Sandbox


class LocalExecutionSandbox(Sandbox):
    """Runs commands and file ops on the host under a thread's user-data tree."""

    def __init__(
        self,
        sandbox_id: str,
        *,
        thread_id: str,
        user_id: str = DEFAULT_USER_ID,
        timeout_seconds: int | None = None,
    ) -> None:
        super().__init__(sandbox_id)
        self.thread_id = thread_id
        self.user_id = user_id
        self.timeout_seconds = timeout_seconds or get_config().sandbox.timeout_seconds
        self.user_data = thread_user_data_dir(thread_id, user_id)
        self.workspace = self.user_data / "workspace"

    def _resolve(self, path: str) -> Path:
        real = virtual_to_real(path, thread_id=self.thread_id, user_id=self.user_id)
        return ensure_within_thread(real, self.thread_id, self.user_id)

    async def execute(self, command: str) -> ExecutionResult:
        env = os.environ.copy()
        env["DEER_FLOW_USER_DATA"] = str(self.user_data)
        env["DEER_FLOW_WORKSPACE"] = str(self.workspace)

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                cwd=str(self.workspace),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
            )
            try:
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=self.timeout_seconds,
                )
            except asyncio.TimeoutError:
                proc.kill()
                await proc.communicate()
                return ExecutionResult(
                    stdout="",
                    stderr=f"Command timed out after {self.timeout_seconds}s",
                    exit_code=124,
                    timed_out=True,
                )
            return ExecutionResult(
                stdout=stdout_b.decode("utf-8", errors="replace"),
                stderr=stderr_b.decode("utf-8", errors="replace"),
                exit_code=proc.returncode or 0,
            )
        except Exception as exc:  # noqa: BLE001
            return ExecutionResult(stdout="", stderr=str(exc), exit_code=1)

    async def read_file(self, path: str) -> str:
        real = self._resolve(path)
        if not real.exists():
            raise FileNotFoundError(f"File not found: {path}")
        return real.read_text(encoding="utf-8")

    async def write_file(self, path: str, content: str) -> None:
        real = self._resolve(path)
        real.parent.mkdir(parents=True, exist_ok=True)
        real.write_text(content, encoding="utf-8")

    async def list_files(self, path: str) -> list[FileEntry]:
        real = self._resolve(path)
        if not real.exists():
            raise FileNotFoundError(f"Directory not found: {path}")
        if not real.is_dir():
            raise NotADirectoryError(f"Not a directory: {path}")
        entries: list[FileEntry] = []
        for child in sorted(real.iterdir(), key=lambda p: p.name.lower()):
            # Present virtual path when under user-data
            try:
                rel = child.relative_to(self.user_data)
                vpath = f"{VIRTUAL_USER_DATA_ROOT}/{rel.as_posix()}"
            except ValueError:
                vpath = str(child)
            entries.append(
                FileEntry(
                    name=child.name,
                    path=vpath,
                    is_dir=child.is_dir(),
                    size=None if child.is_dir() else child.stat().st_size,
                )
            )
        return entries

    async def cleanup(self) -> None:
        # Local sandbox leaves files on disk intentionally (thread persistence).
        return None
