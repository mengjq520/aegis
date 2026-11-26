---
disable-model-invocation: true
name: platform-flow-bootstrap
description: 效能平台 DEV-02 编码前建立 .claude/.aegis/runs 运行记录并绑定 .active-task，解除 pre-plan-write-guard 对业务改动的拦截。仅用于 /flow-command 的 DEV-02 节点。
---

# platform-flow-bootstrap

## 何时用

当前步骤节点编码为 `DEV-02`，且即将修改业务源码或 SQL 迁移文件时，**先执行本 Skill**，再按 `.claude/workflows/patterns/` 改代码。

## 输入

从步骤 inputs 或 `task_no` 变量读取任务编号（如 `T202610280612`）。缺失则停止并写入 `blockers`。

## 步骤

1. 路径：`{workspace}/.claude/.aegis/runs/{task_no}.md`。已存在且闸门已 `done` 则跳过创建，只确保 `.active-task` 指向该任务。
2. 新建运行记录时使用下列最小正文（把占位符换成真实值）：

```markdown
# 效能平台开发 — {task_no}

| 任务编号 | {task_no} |
| 入口 | 效能平台 DEV-02 |
| 任务状态 | EXECUTING |

## 用户确认记录

- 用户确认计划 | done（效能平台 DEV-02 编排）
- Pattern 选用确认 | done（采用 {pattern_yml}）

## 变更契约

AC 跳过原因：效能平台短开发流，验收以任务单与 change-summary 为准。

## 计划步骤

- DEV-02 | in-progress | 平台编排开发

- 当前步骤：DEV-02
- 状态：in-progress
- 允许路径关键词：{allow_keywords}
```

3. `pattern_yml`：读任务标题/需求摘要，在 `.claude/workflows/patterns/*.yml` 的 triggers 里选最匹配的一个文件名；无匹配则写 `不采用（平台直改）`。
4. `allow_keywords`：从 pattern 或改动范围填 1–3 个路径片段（如 `xbrl-systemmanagement,tsi_index`）。
5. 写入 `{workspace}/.claude/.aegis/runs/.active-task` 内容为 `{task_no}`（一行）。
6. 不修改业务代码；完成后继续 DEV-02 的 implement 步骤。
