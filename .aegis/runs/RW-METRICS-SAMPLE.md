# Aegis 任务运行记录 — 度量样例（可删）

<!-- aegis:sample-fixture -->

> 本文件是 metrics 演示夹具，不代表真实进行中的任务；写入护栏/提交护栏在选择"当前任务记录"时会忽略本文件。

## 基本信息

| 字段     | 内容              |
| -------- | ----------------- |
| 任务编号 | RW-METRICS-SAMPLE |
| 入口     | `/do-task`        |
| 触发时间 | 2026-08-01        |
| 完成时间 | 2026-08-01        |
| 当前阶段 | done              |
| 操作者   | sample            |

## 阶段状态

| 阶段           | 状态    | 关键输出 |
| -------------- | ------- | -------- |
| 用户确认计划   | done    |          |
| 分类与记忆检索 | done    |          |
| 执行开发       | done    |          |
| 验证结果       | done    |          |
| 代码审查       | done    |          |
| 回填任务单     | done    |          |
| 可选提交       | skipped |          |
| 经验提炼       | skipped |          |

## 度量（Metrics）

| 指标                 | 值          | 说明 |
| -------------------- | ----------- | ---- |
| completed            | yes         |      |
| verification_skipped | no          |      |
| p0_count             | 0           |      |
| p1_count             | 1           |      |
| pattern              | fix-bug.yml |      |
| gate_bypassed        | no          |      |

## 验证记录

| 命令/方式 | 结果 | 说明 |
| sample smoke | pass | metrics fixture |

## 用户确认记录

- 用户确认计划 | done
- Pattern 选用确认 | done（采用 fix-bug.yml）
- P0已确认放行 | pending
- 高风险已确认 | pending
