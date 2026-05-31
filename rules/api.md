---
name: api
type: rule
description: 对外分发与 MCP 集成的约定（dev-hub、install 路径）
version: 0.1.0
status: draft
targets: [cursor]
globs: [".mcp.json", "**/SKILL.md"]
alwaysApply: false
priority: 30
---

# API / MCP

- 任务系统：仅通过 `dev-hub` MCP，配置见 `.mcp.json`
- 禁止臆造接口名、表名、任务单字段
