---
title: MCP
description: 通过 Model Context Protocol 接入外部工具。
---

# MCP

[Model Context Protocol（MCP）](https://modelcontextprotocol.io/) 让 DeerFlow 用标准方式挂载外部工具与数据源。

## 本版能力

- 支持 HTTP/SSE 与 stdio 传输
- 工具名可加服务器前缀，避免冲突
- **延迟加载**：先目录发现，再用 `tool_search` 提升后调用
- 可在「设置 → MCP 配置」编辑 JSON 并保存

## 配置位置

写入 `extensions_config.json` 的 `mcp` 段（也可经 API `PATCH /api/mcp/config`）。

示例结构：

```json
{
  "servers": {
    "demo": {
      "enabled": true,
      "type": "stdio",
      "command": "python",
      "args": ["-m", "my_mcp_server"]
    }
  }
}
```

## 建议流程

1. 准备并启动 MCP 服务器
2. 在设置里登记连接信息
3. 在对话中让 Agent 搜索并调用相关工具

凭据应放在服务端安全配置中，不要塞进前端或随意写进提示词。
