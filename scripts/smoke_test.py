"""Smoke test for DeerFlow gateway + model invoke. Writes debug NDJSON logs."""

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
        "runId": "post-fix",
        "hypothesisId": hypothesis_id,
        "location": location,
        "message": message,
        "data": data,
        "timestamp": int(time.time() * 1000),
    }
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


async def main() -> int:
    from deerflow.config.loader import get_config, resolve_config_path
    from deerflow.models.factory import create_chat_model
    from deerflow.agents.lead_agent.agent import make_lead_agent
    from deerflow.persistence import threads as thread_store
    from app.gateway.run_manager import stream_agent_run
    from fastapi.testclient import TestClient
    from app.gateway.main import app

    path = resolve_config_path()
    cfg = get_config(force_reload=True)
    m0 = cfg.models[0]
    dbg(
        "H4",
        "smoke_test.py:config",
        "config loaded",
        {
            "config_path": str(path),
            "model_name": m0.name,
            "model_id": m0.model,
            "base_url": m0.base_url,
            "has_key": bool(m0.api_key),
        },
    )

    try:
        graph = make_lead_agent({"configurable": {"thread_id": "smoke-thread", "user_id": "local"}})
        dbg("H2", "smoke_test.py:agent", "agent ok", {"type": type(graph).__name__})
    except Exception as exc:  # noqa: BLE001
        dbg("H2", "smoke_test.py:agent", "agent failed", {"error_type": type(exc).__name__, "error": str(exc)[:500]})
        return 2

    try:
        llm = create_chat_model(None, thinking_enabled=False)
        resp = await llm.ainvoke([{"role": "user", "content": "Reply with exactly: OK"}])
        text = getattr(resp, "content", str(resp))
        dbg(
            "H5",
            "smoke_test.py:invoke",
            "model invoke ok",
            {"reply_preview": str(text)[:120], "reply_len": len(str(text))},
        )
    except Exception as exc:  # noqa: BLE001
        dbg(
            "H5",
            "smoke_test.py:invoke",
            "model invoke failed",
            {"error_type": type(exc).__name__, "error": str(exc)[:600]},
        )
        return 5

    # REST via TestClient (no SSE — TestClient.stream deadlocks with EventSourceResponse)
    client = TestClient(app)
    for path_url in ["/api/health", "/api/models", "/api/threads"]:
        r = client.get(path_url)
        dbg("H3", "smoke_test.py:api", "get", {"path": path_url, "status": r.status_code})
        if r.status_code >= 400:
            return 3

    created = client.post("/api/threads", json={"title": "smoke"})
    dbg(
        "H3",
        "smoke_test.py:api",
        "create thread",
        {"status": created.status_code, "body_keys": list((created.json() or {}).keys())},
    )
    if created.status_code >= 400:
        return 3

    # Stream via run_manager directly (proven path; avoids TestClient SSE hang)
    meta = thread_store.create_thread(title="smoke-stream-direct", user_id="local")
    tid = meta["thread_id"]
    events: list[str] = []

    async def consume() -> None:
        async for name, _payload in stream_agent_run(
            thread_id=tid,
            message="Reply with exactly one word: hello",
            user_id="local",
        ):
            events.append(name)
            if name in ("run_finished", "error"):
                break

    try:
        await asyncio.wait_for(consume(), timeout=75.0)
        dbg("H3a", "smoke_test.py:stream", "stream ok", {"events": events, "count": len(events)})
        return 0 if "run_finished" in events and "error" not in events else 4
    except asyncio.TimeoutError:
        dbg("H3a", "smoke_test.py:stream", "TIMEOUT", {"events": events})
        return 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
