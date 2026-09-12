---
description: 模式 B：经 dev-workitem 结合设计方案落地物料
argument-hint: [T-xxxxx 任务编号]
---

主会话加载 `.claude/skills/dev-workitem/SKILL.md`，固定 `mode=workitem`（任务分支 · 模式 B），再按 `.claude/workflows/do-task.yml` 执行，Workflow `mode=task`。
任务编号来自 `$ARGUMENTS`。

- 标题为需求设计/详细设计 → 改道 design-task（模式 A）
- 主输入：已确认设计方案 → 主产出：落地物料
- 见 `references/task-modes.md` 与 `references/gates.md`
