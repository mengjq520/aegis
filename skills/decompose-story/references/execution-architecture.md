# 执行架构

**智能体 = 主会话加载本 Skill。** 效能 MCP 须经 Skill 步骤调用；禁止盲调；不经专职子 Agent。

**状态流转由本 Skill 执行**（需求受理/分解、任务 G0–G5）。Workflow 只在需要其他 Skill 时编排。

**待办列表不是本 Skill。** 唯一入口：`skills/dev-inbox/SKILL.md`（`/do-today`）。

```
用户 ──► 主会话(加载 decompose-story) ──► Skill/references ──► 大模型
              ▲                                              │
              └──────── MCP(dev-hub) ◄───────────────────────┘
```

## Slash 入口

| 输入                       | 动作                                                            |
| -------------------------- | --------------------------------------------------------------- |
| `/do-today` / 我的待办     | **`dev-inbox`**（本 Skill 不拉列表）                            |
| `/dev-hub` + 需求或 T 编号 | **本 Skill 唯一工作项入口**（按编号分流）                       |
| `/design-task`             | 本 Skill 模式 A；Workflow 只插入 research / grilling / delivery |
| `/do-task`                 | 本 Skill 至 G2；其后编码/验证/审查由 `do-task.yml`              |
| 回填 / `update_task_info`  | `skills/dev-backfill/SKILL.md`                                  |
