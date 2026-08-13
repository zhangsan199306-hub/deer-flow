"""Community web_search tool (Tavily)."""

from __future__ import annotations

import os
from typing import Any

import httpx
from langchain_core.tools import tool


@tool("web_search")
async def web_search(query: str, max_results: int = 5) -> str:
    """Search the web via Tavily. Requires TAVILY_API_KEY in the environment."""
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key:
        return (
            "Error: TAVILY_API_KEY is not set. "
            "Add it to your .env or environment to enable web_search."
        )
    payload: dict[str, Any] = {
        "api_key": api_key,
        "query": query,
        "max_results": max(1, min(max_results, 10)),
        "include_answer": False,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post("https://api.tavily.com/search", json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:  # noqa: BLE001
        return f"Error: web_search failed ({type(exc).__name__}: {exc})"

    results = data.get("results") or []
    if not results:
        return f"No results for: {query}"
    lines = [f"Search results for: {query}"]
    for i, item in enumerate(results, 1):
        title = item.get("title") or "Untitled"
        url = item.get("url") or ""
        content = (item.get("content") or "").strip()
        lines.append(f"{i}. {title}\n   URL: {url}\n   {content}")
    return "\n\n".join(lines)
