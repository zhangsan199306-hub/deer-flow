---
title: Configuration
description: Environment and API settings for the DeerFlow frontend.
---

# Configuration

The frontend talks to the DeerFlow API through a small client layer under `src/core/api`.

## Environment

Create a `.env.local` in `frontend/` when you need to override defaults:

```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

If unset, the client falls back to the development default configured in the API helper.

## Workspace routes

| Route | Purpose |
| --- | --- |
| `/workspace/chats` | Thread list / empty state |
| `/workspace/chats/[thread_id]` | Active conversation |

## Build

```bash
pnpm build
pnpm start
```

Ensure the API is reachable from the browser origin you serve in production (CORS / reverse proxy as needed).
