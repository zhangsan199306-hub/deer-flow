# DeerFlow

无数据库的网页版 AI Agent：聊天、本机沙箱、技能、分身、记忆、MCP、语音输入；含落地页 / 博客 / 文档站。

本版功能点见 [`本版功能范围.md`](./本版功能范围.md)。完整需求见 [`需求.md`](./需求.md)。

## 快速开始

1. 在 [`config.yaml`](./config.yaml) 填写模型名称 / URL / Key。
2. 首次安装依赖：

```bat
scripts\install.bat
```

3. 一键启动前后端（两个窗口）：

```bat
scripts\dev.bat
```

**不要**在 PowerShell 里直接敲 `pnpm`：本机 `E:\node\pnpm`（Corepack）已坏，且 `.ps1` 会被执行策略拦截。脚本会自动用可用的 `%APPDATA%\npm\pnpm.cmd`。

临时手动装前端依赖：

```bat
scripts\pnpm.bat install
```

- 前端：http://localhost:3000  
- Gateway：http://localhost:8001  
- 启动日志：`scripts\startup-debug.log`

## 目录

| 路径 | 说明 |
|------|------|
| `backend/app/gateway/` | FastAPI Gateway |
| `backend/packages/harness/deerflow/` | Agent / 沙箱 / 技能 / 记忆 / MCP |
| `frontend/` | Next.js 工作区 + 站点 |
| `skills/public/` | 内置技能 |
| `.deer-flow/` | 本地数据目录（线程、记忆等） |

## 本版不做

数据库、IM、定时任务、浏览器遥控、可观测全家桶、插件/ACP、K8s/E2B 沙箱。
