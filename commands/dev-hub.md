---
description: 效能工作项唯一入口：需求或任务编号走 decompose-story
argument-hint: [需求编号 / 任务编号 T…]
---

主会话加载 `.claude/skills/decompose-story/SKILL.md`（不经子 Agent、不另走其他 Slash）。

| 输入             | 动作                         |
| ---------------- | ---------------------------- |
| 12 位 / `#`+数字 | 需求分支：受理 / 分解 / 安排 |
| `T…`             | 任务分支：G0→模式 A/B        |
| 无编号           | 停止；待办用 `/do-today`     |

参数：`$ARGUMENTS`。禁止跳过 Skill 盲调 MCP。

模式 A 后续插调研用 `design-task.yml`；模式 B 落地用 `do-task.yml`。
