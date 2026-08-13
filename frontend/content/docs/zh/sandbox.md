---
title: 沙箱
description: Agent 读写文件与执行命令的隔离工作区。
---

# 沙箱

本版使用本机 Local 沙箱：工具在线程专属目录下执行，映射为虚拟路径 `/mnt/user-data/...`。

## 目录结构

```
user-data/
├── uploads/      # 用户上传（参考）
├── workspace/    # Agent 工作区（可读写）
└── outputs/      # 最终产物（交付给你）
```

## 可用工具（常见）

- `bash` — 执行命令
- `read_file` / `write_file` / `str_replace` — 读改文件
- `ls` — 列目录

## 安全相关中间件

- 工具输出过大时会截断或外化
- 写前必读（可配置）
- 命令审计与错误回传，避免一次失败就整轮崩溃

## 界面

对话右侧「产物」面板会列出 `outputs/` 下的文件（有产出时显示）。
