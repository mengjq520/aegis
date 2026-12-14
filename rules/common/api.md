---
paths:
  - ".mcp.json"
  - ".claude/.mcp.json"
  - ".claude/settings.json"
  - ".claude/skills/aegis-mode/**"
  - ".claude/skills/requirement-intake/**"
  - ".claude/skills/design-plan-writeback/**"
  - ".claude/skills/dev-hub-task-handoff/**"
  - ".claude/workflows/*.yml"
---

# API / MCP

下列条款均为必须。未写出的习惯不作为闸门。

- 任务系统使用宿主当前已配置的 `dev-hub` MCP，或按主模式契约使用已安装的 dev-cli。先确认可用工具和实际配置，不假定框架根目录提供 MCP 配置。
- 禁止臆造接口名、表名、任务单字段或状态值。
- 权威任务查询失败时，按主模式契约尝试可用的只读传输；仍无法取得必要事实时停止对应任务门禁并说明原因，不猜测任务详情。
- 调用 MCP 前先读当前工具的 input schema，只用已核实的字段（如 `get_story_info(story_num=...)`、`get_task_info(task_number=...)`），不猜参数。已安装 dev-cli 时用 `dev-cli mcp <tool> -h` 取契约，再以 `--param` 传 JSON。
- 同一事务只选一种可用传输。结果未知先查询，不切换传输重复写入。
