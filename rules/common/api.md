---
description: MCP、.mcp.json、任务单字段、dev-hub、任务回填
alwaysApply: false
paths: .mcp.json, .claude/.mcp.json, **/SKILL.md, .claude/workflows/*.yml
---

# API / MCP

下列条款均为必须。未写出的习惯不作为闸门。

- 任务系统仅通过 `dev-hub` MCP 访问，生效配置位于框架根目录 `.mcp.json`（与 CLAUDE.md 同级）。
- 禁止假设项目根存在另一份 `.mcp.json`。
- 禁止臆造接口名、表名、任务单字段或状态值。
- MCP 查询失败时必须停止并说明原因，不允许猜测任务详情继续开发。
- 任务单回填必须通过 `skills/dev-workitem/SKILL.md` 的 `backfill` 模式。
