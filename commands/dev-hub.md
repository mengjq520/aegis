---
description: 效能工作项统一入口：待办、详情、计划、操作与回填
argument-hint: [自然语言意图 / 需求编号 / 任务编号 T…]
---

主会话加载 `.claude/skills/dev-workitem/SKILL.md`（不经子 Agent），根据 `$ARGUMENTS` 选择 `mode=inbox|detail|plan|workitem|backfill`。

| 输入                            | mode       |
| ------------------------------- | ---------- |
| 待办意图                        | `inbox`    |
| 查询、解释或只有编号            | `detail`   |
| 生成计划                        | `plan`     |
| 受理、拆分、启动或设计/开发分流 | `workitem` |
| 明确回填或更新任务信息          | `backfill` |

明确意图优先于编号形态；不明确时先问，不调用写工具。禁止跳过 Skill 盲调 MCP。

模式 A 后续插调研用 `design-task.yml`；模式 B 落地用 `do-task.yml`。
