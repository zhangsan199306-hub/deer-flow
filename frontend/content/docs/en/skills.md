---
title: Skills
description: Loadable capabilities the agent can attach to a task.
---

# Skills

Skills are modular capability packs: prompts, tools, and optional resources the agent loads when a task needs them.

## Mental model

- A skill is **opt-in** for a session or turn
- Loading a skill expands what the agent knows how to do
- Unused skills stay out of context

## Authoring tips

1. Keep the skill focused on one job
2. Prefer clear tool contracts over long prose
3. Document failure modes the agent should handle

## Stub status

This page is a stub for the Phase D site. Wire skill discovery and attach UI to your backend catalog when ready.
