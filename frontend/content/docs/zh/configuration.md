---
title: 配置
description: 模型、环境变量与前后端连接方式。
---

# 配置

## 模型（推荐写在 config.yaml）

在项目根目录 `config.yaml` 的 `models` 段填写三项：

```yaml
models:
  - name: default
    display_name: 默认模型
    use: langchain_openai:ChatOpenAI
    model: 你的模型名称
    api_key: 你的模型Key
    base_url: 你的模型URL
```

OpenAI 兼容接口一般把 `base_url` 写成带 `/v1` 的地址。

也可用 `.env` 中的 `OPENAI_API_KEY` / `OPENAI_BASE_URL`，与配置里的 `$变量` 展开配合使用。

## 前端 API 地址

前端默认连接 `http://localhost:8001`。需要覆盖时，在 `frontend/.env.local` 写入：

```bash
NEXT_PUBLIC_API_URL=http://localhost:8001
```

## 工作区路由

| 路由 | 用途 |
| --- | --- |
| `/workspace/chats` | 对话列表 |
| `/workspace/chats/[thread_id]` | 具体对话 |
| `/workspace/settings` | 模型 / 技能 / MCP / 记忆 / 主题 |

## 本地数据（无数据库）

线程、记忆等落在 `{DEER_FLOW_HOME}`（默认 `.deer-flow/`）下的用户目录中。

## 构建前端

```bat
cd frontend
..\scripts\pnpm.bat build
..\scripts\pnpm.bat start
```
