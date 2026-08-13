---
name: research
description: Research a topic with web search/fetch and synthesize a clear brief with citations.
---

# Research Skill

Use this skill when the user asks you to investigate a topic, compare options, or gather current facts.

## Workflow

1. Clarify the research question and success criteria if ambiguous (use `ask_clarification`).
2. Use `web_search` to find high-quality sources.
3. Use `web_fetch` on the most promising URLs to extract primary content.
4. Synthesize findings in clear prose with citations as `[citation:Title](URL)`.
5. End with a short **Sources** section.
6. Optionally write a polished brief under `/mnt/user-data/outputs/`.

## Rules

- Prefer primary sources over aggregators when possible.
- Distinguish facts from speculation.
- If `TAVILY_API_KEY` is missing and search fails, say so and fall back to user-provided URLs or prior knowledge with clear caveats.
