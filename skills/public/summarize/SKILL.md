---
name: summarize
description: Summarize long documents or conversation context into a concise brief.
---

# Summarize Skill

Use when the user wants a summary of files, pasted content, or the thread so far.

## Workflow

1. Identify the source material (uploads, workspace files, or recent messages).
2. Read the material with `read_file` / `ls` as needed.
3. Produce a short executive summary (1–2 paragraphs) plus optional bullet key points if the user asked for a list.
4. Save polished output under `/mnt/user-data/outputs/` when the user wants a deliverable.
