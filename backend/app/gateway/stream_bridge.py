"""SSE helpers for streaming agent runs."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

from sse_starlette.sse import ServerSentEvent


def encode_sse(event: str, data: Any, *, event_id: str | None = None) -> ServerSentEvent:
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, default=str)
    return ServerSentEvent(event=event, data=payload, id=event_id)


async def bridge_events(events: AsyncIterator[tuple[str, Any]]) -> AsyncIterator[ServerSentEvent]:
    """Yield ServerSentEvent from (event_name, payload) pairs."""
    idx = 0
    async for name, payload in events:
        idx += 1
        yield encode_sse(name, payload, event_id=str(idx))
