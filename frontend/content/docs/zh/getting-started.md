---
title: 快速开始
description: 安装依赖并打开第一个 DeerFlow 工作区对话。
---

# 快速开始

DeerFlow 是面向技能、沙箱与记忆的 Agent 工作区：在浏览器里对话，Agent 可改文件、跑命令、调用外部工具。

## 前置条件

- Python 3.12+
- Node.js 20+
- 在项目根目录 `config.yaml` 中填好模型名称、URL、Key

## 一键安装与启动（Windows）

在项目根目录：

```bat
scripts\install.bat
scripts\dev.bat
```

会打开两个窗口：

- Gateway：http://127.0.0.1:8001
- 前端：http://127.0.0.1:3000

> 本机若 `pnpm` 报错，请用 `scripts\pnpm.bat`，不要直接依赖 `E:\node\pnpm`（Corepack 可能损坏）。

## 第一次对话

1. 打开 http://localhost:3000 ，点「打开应用」或进入 `/workspace/chats`
2. 左侧点「新建」创建对话
3. 输入目标并发送，回复会流式显示

## 下一步

- [配置](./configuration) — 模型与 API 地址
- [技能](./skills) — 能力包与斜杠激活
- [沙箱](./sandbox) — 文件与命令执行边界
- [记忆](./memory) — 跨轮次事实
- [MCP](./mcp) — 外部工具接入
