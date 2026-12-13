---
paths:
  - ".mcp.json"
  - ".claude/.mcp.json"
  - ".claude/settings.json"
  - ".claude/skills/aegis-mode/playbooks/requirement.md"
  - ".claude/skills/aegis-mode/playbooks/design.md"
  - ".claude/skills/aegis-mode/playbooks/handoff.md"
  - ".claude/skills/aegis-mode/playbooks/release.md"
  - ".claude/skills/aegis-mode/playbooks/delivery-full.md"
  - ".claude/skills/aegis-mode/references/context.md"
  - ".claude/skills/artifact-recovery/**"
  - ".claude/skills/requirement-analysis/**"
  - ".claude/skills/document-delivery/**"
  - ".claude/skills/requirement-intake/**"
  - ".claude/skills/design-spec/**"
  - ".claude/skills/version-baseline/**"
  - ".claude/skills/design-plan-writeback/**"
  - ".claude/skills/dev-hub-task-handoff/**"
  - ".claude/workflows/*.yml"
---

# API / MCP

下列条款均为必须。未写出的习惯不作为闸门。

- 任务系统使用宿主当前已配置的 `dev-hub` MCP，或按任务上下文契约使用已安装的 dev-cli。先确认可用工具和实际配置，不假定框架根目录提供 MCP 配置。
- 禁止臆造接口名、表名、任务单字段或状态值。只有任务号或故事号而没有明确目标时，先只读核实详情，不默认完整交付。
- 平台写入、版本操作和提交仅由主会话在当前授权范围内执行；本地只读取证可委派原生 Explore。证据或授权有疑点时按需读 `.claude/skills/aegis-mode/references/context.md`，不把它作为所有任务的前置步骤。
- 权威任务查询失败时，按任务上下文契约尝试可用的只读传输；仍无法取得必要事实时停止对应任务门禁并说明原因，不猜测任务详情。
