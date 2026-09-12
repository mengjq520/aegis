# 执行架构

**智能体 = 主会话加载本 Skill。** 效能 MCP 须经 Skill 步骤调用；禁止盲调；不经专职子 Agent。

**五种操作由本 Skill 按模式执行**：待办、详情、计划、工作项状态流转和回填。Workflow 只在需要其他 Skill 时编排。

```
用户 ──► 主会话(加载 dev-workitem) ──► Skill/references ──► 大模型
              ▲                                              │
              └──────── MCP(dev-hub) ◄───────────────────────┘
```

## Slash 入口

| 输入                      | 动作                                                   |
| ------------------------- | ------------------------------------------------------ |
| `/do-today` / 我的待办    | 本 Skill `mode=inbox`                                  |
| `/dev-hub`                | 本 Skill按用户意图路由；只有编号时走 `mode=detail`     |
| `/design-task`            | 本 Skill `mode=workitem` 模式 A；Workflow 插入其他能力 |
| `/do-task`                | 本 Skill `mode=workitem` 至 G2；其后由 `do-task.yml`   |
| 回填 / `update_task_info` | 本 Skill `mode=backfill`，写入前确认                   |
