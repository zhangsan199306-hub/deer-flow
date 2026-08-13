---
title: Getting Started
description: Install and open your first DeerFlow workspace thread.
---

# Getting Started

DeerFlow is an agent workspace for chat-driven work with skills, sandbox tools, and memory.

## Prerequisites

- Node.js 20+
- A running DeerFlow backend API
- `pnpm` (recommended) or npm

## Run the frontend

```bash
cd frontend
pnpm install
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000). The landing page links into the workspace at `/workspace/chats`.

## First conversation

1. Click **Open app** or go to `/workspace/chats`
2. Create a new thread
3. Send a goal—DeerFlow will respond in the thread view

## Next steps

- [Configuration](./configuration) — point the UI at your API
- [Skills](./skills) — load specialized capabilities
- [Sandbox](./sandbox) — understand tool execution boundaries
