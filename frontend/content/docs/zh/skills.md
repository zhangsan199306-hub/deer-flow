---
title: 技能
description: Agent 可按任务加载的能力包。
---

# 技能

技能是模块化能力包：每个技能是一个含 `SKILL.md` 的目录，Agent 可按需读取并遵从其中的流程。

## 目录位置

- `skills/public/` — 内置技能
- `skills/custom/` — 自定义技能

## 使用方式

1. **渐进加载**：系统提示里先看到技能目录，匹配后再用 `read_file` 读完整 `SKILL.md`
2. **斜杠激活**：在输入框发送 `/技能名 任务描述`，会注入已激活技能上下文
3. **设置页**：在「设置 → 技能」中启用 / 禁用

## 编写建议

1. 一个技能只做一件事
2. 流程写清楚，失败情况也写明
3. 用 `skill_manage` 管理技能文件（若已开启技能进化），避免手写破坏包结构

## 相关 API

- `GET /api/skills`
- `PATCH /api/skills/{name}`
- `POST /api/skills/reload`
