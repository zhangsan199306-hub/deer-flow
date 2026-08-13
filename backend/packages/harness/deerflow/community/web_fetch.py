"""Community web_fetch tool — HTTP fetch + light text extraction."""

from __future__ import annotations

import re

import httpx
from langchain_core.tools import tool

TAG_RE = re.compile(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", re.IGNORECASE)
HTML_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\n{3,}|\s{2,}")


def _html_to_text(html: str) -> str:
    cleaned = TAG_RE.sub(" ", html)
    cleaned = HTML_RE.sub(" ", cleaned)
    cleaned = (
        cleaned.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
    )
    cleaned = WS_RE.sub(lambda m: "\n\n" if "\n" in m.group(0) else " ", cleaned)
    return cleaned.strip()


@tool("web_fetch")
async def web_fetch(url: str, max_chars: int = 20000) -> str:
    """Fetch a URL and return extracted text content (best-effort HTML stripping)."""
    if not url.startswith(("http://", "https://")):
        return "Error: url must start with http:// or https://"
    try:
        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "DeerFlow/0.1 (+https://local)"},
        ) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "")
            text = resp.text
    except Exception as exc:  # noqa: BLE001
        return f"Error: web_fetch failed ({type(exc).__name__}: {exc})"

    if "html" in content_type.lower() or text.lstrip().startswith("<"):
        text = _html_to_text(text)
    if len(text) > max_chars:
        text = text[:max_chars] + f"\n\n...[truncated, {len(text) - max_chars} chars omitted]"
    return f"URL: {url}\n\n{text}"
