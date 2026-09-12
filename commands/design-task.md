---
description: 模式 A：经 dev-workitem 读背景+描述写设计方案
argument-hint: <任务编号 T…>
---

主会话加载 `.claude/skills/dev-workitem/SKILL.md`，固定 `mode=workitem`（任务分支 · 模式 A），再按 `.claude/workflows/design-task.yml` 执行。
任务编号为 `$ARGUMENTS`。

- 主输入：需求背景 + 需求描述 → 主产出：设计方案
- 见 `skills/dev-workitem` 模式 A（`task-modes.md`、`references/design-proposal.md`、`template/design-proposal.md`）
