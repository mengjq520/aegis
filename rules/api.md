---
description: dev-hub MCP 与任务系统集成边界
alwaysApply: false
paths: .mcp.json,.claude/.mcp.json,**/SKILL.md,.claude/workflows/*.yml
---

# API / MCP

- 任务系统仅通过 `dev-hub` MCP 访问，生效配置必须位于业务项目根 `.mcp.json`。
- `.claude/.mcp.json` 只能作为 Aegis 模板参考，不能假设 Claude Code 会按项目 MCP 自动加载它。
- 禁止臆造接口名、表名、任务单字段或状态值。
- MCP 查询失败时必须停止并说明原因，不允许猜测任务详情继续开发。
- 任务单回填必须通过 `.claude/skills/update-task-info/SKILL.md` 的流程。
