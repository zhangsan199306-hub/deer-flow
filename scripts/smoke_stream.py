"""Focused stream smoke: call stream_agent_run with timeout (no TestClient SSE)."""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "debug-bf7c6c.log"
sys.path.insert(0, str(ROOT / "backend"))


def dbg(hypothesis_id: str, location: str, message: str, data: dict) -> None:
    payload = {
        "sessionId": "bf7c6c",
        "runId": "smoke2",
        "hypothesisId": hypothesis_id,
        "location": location,
        "message": message,
        "data": data,
        "timestamp": int(time.time() * 1000),
    }
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


async def run_stream(timeout: float = 75.0) -> int:
    from deerflow.persistence import threads as thread_store
    from app.gateway.run_manager import stream_agent_run

    meta = thread_store.create_thread(title="smoke2-stream", user_id="local")
    tid = meta["thread_id"]
    dbg("H3a", "smoke_stream.py", "thread created", {"thread_id": tid})

    events: list[str] = []

    async def consume() -> None:
        async for name, payload in stream_agent_run(
            thread_id=tid,
            message="Reply with exactly one word: hello",
            user_id="local",
        ):
            events.append(name)
            dbg(
                "H3b",
                "smoke_stream.py",
                "event",
                {
                    "event": name,
                    "keys": list(payload.keys())[:8] if isinstance(payload, dict) else None,
                    "token_len": len(str(payload.get("content", ""))) if name == "token" and isinstance(payload, dict) else None,
                },
            )
            if name in ("run_finished", "error"):
                break

    try:
        await asyncio.wait_for(consume(), timeout=timeout)
        dbg("H3a", "smoke_stream.py", "consume ok", {"events": events, "count": len(events)})
        return 0 if "run_finished" in events else 1
    except asyncio.TimeoutError:
        dbg("H3a", "smoke_stream.py", "TIMEOUT", {"events_so_far": events, "count": len(events)})
        return 2
    except Exception as exc:  # noqa: BLE001
        dbg(
            "H3a",
            "smoke_stream.py",
            "consume failed",
            {"error_type": type(exc).__name__, "error": str(exc)[:500], "events": events},
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run_stream()))
