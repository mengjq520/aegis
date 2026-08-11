# Aegis 任务运行记录

> 文件路径：`.claude/.aegis/runs/<task_id>.md`（业务仓根目录下的 `.claude/` 子目录内，与 `.claude/CLAUDE.md` 同级；本文所在的 Aegis 源仓内则为 `.aegis/runs/<task_id>.md`）

## 基本信息

| 字段     | 内容                                                     |
| -------- | -------------------------------------------------------- |
| 任务编号 |                                                          |
| 入口     | `/do-today` / `/do-task` / `/create-feature` / `/hotfix` |
| 触发时间 |                                                          |
| 完成时间 |                                                          |
| 任务状态 | PENDING                                                  |
| 当前阶段 |                                                          |
| 风险等级 | LOW / MEDIUM / HIGH                                      |
| 操作者   |                                                          |

> 任务状态只允许：PENDING、ANALYZING、PLANNING、EXECUTING、VALIDATING、REVIEWING、WAITING_GATE、WAITING_HUMAN、COMPLETED、FAILED。

## 阶段状态

| 阶段            | 状态                               | 关键输出 |
| --------------- | ---------------------------------- | -------- |
| 拉取待办        | pending / done / skipped / blocked |          |
| 确认任务        | pending / done / skipped / blocked |          |
| 获取详情        | pending / done / blocked           |          |
| 需求清晰度检查  | pending / done / blocked           |          |
| Skill/Tool 发现 | pending / done / skipped / blocked |          |
| 影响分析        | pending / done / blocked           |          |
| 分解计划        | pending / done / blocked           |          |
| 用户确认计划    | pending / done / blocked           |          |
| 分类与记忆检索  | pending / done / skipped / blocked |          |
| 执行开发        | pending / done / blocked           |          |
| 验证结果        | pending / done / blocked           |          |
| 代码审查        | pending / done / blocked           |          |
| 质量门禁        | pending / done / skipped / blocked |          |
| 回填任务单      | pending / done / blocked           |          |
| 交付报告        | pending / done / blocked           |          |
| 可选提交        | pending / done / skipped / blocked |          |
| 经验提炼        | pending / done / skipped / blocked |          |

## 度量（Metrics）

> 任务结束或阶段完成时填写；`aegis_harness.py metrics` 会扫描本节做汇总。

| 指标                 | 值   | 说明                                     |
| -------------------- | ---- | ---------------------------------------- |
| completed            | no   | yes / no（全部关键阶段 done 或 skipped） |
| verification_skipped | no   | yes = 验证阶段 skipped 或无命令证据      |
| p0_count             | 0    | 审查记录中 P0 条数                       |
| p1_count             | 0    | 审查记录中 P1 条数                       |
| pattern              | none | none / 文件名如 fix-bug.yml              |
| gate_bypassed        | no   | yes = 曾绕过计划/高风险确认（不应发生）  |
| retry_count          | 0    | 验证失败后的自动修复重试次数，默认上限 3 |

## Context Engine 快照

| 上下文            | 证据 |
| ----------------- | ---- |
| Repository/Branch |      |
| Git Status        |      |
| 技术栈/构建工具   |      |
| 当前模块          |      |
| 上下游依赖        |      |
| 接口/数据库对象   |      |
| 适用项目规范      |      |
| 可用 MCP/Tool     |      |

## 能力发现与影响分析

- 匹配 Skill：
- 匹配 Pattern：
- 建议 Agent：
- 使用 MCP/Tool：
- 未匹配 Skill 原因：
- WHY：
- WHAT：
- IMPACT（文件/模块/接口/数据/兼容性/安全/回滚）：
- 步骤依赖与可并行项：

## 需求清晰度

| 等级    | 结论 |
| ------- | ---- |
| P0 阻断 |      |
| P1 风险 |      |
| P2 提醒 |      |

## 决策对齐（grilling）

> 计划确认前的可选决策树闭合；不代替「用户确认计划」。无开放分支时标 skipped。

- 状态：pending / done / skipped / blocked
- 已闭合：
- 共享理解确认：pending / done

## 诊断反馈环

> `fix-bug` 等缺陷类 pattern 使用：须先有可红命令证据，再谈根因。

- 命令：
- 已执行输出摘要：
- 对准原症状：是 / 否
- 可重复性：

## 当前模式步骤

> 匹配到开发模式时由 Claude 自动填写，hooks 用此信息做路径约束。

- 模式：（无 / .claude/workflows/patterns/xxx.yml）
- 当前步骤：
- 允许路径关键词：
- 禁止路径关键词：
- 状态：pending / in-progress / done / skipped

## 用户确认记录

> Hook 只认本节文本，不认聊天内容。标 `done` 前须收到用户显式确认（「确认」「同意」「go」「继续」「按计划执行」等）。
> LOW 风险框架/文档维护不创建业务运行记录；MEDIUM/HIGH 风险业务变更按本节 Gate 执行。

- 任务选择确认：
- 需求假设确认：
- 开发计划确认：
- 用户确认计划 | pending（用户显式确认后改为 **done**，Hook 据此放行业务文件写入）
- 高风险已确认 | pending（涉及 SQL/生产配置/安全模块时填写，用户确认风险后改为 **done**）
- Pattern 选用确认 | pending（采用 / 不采用 + pattern 名；未确认不得开发）
- P0已确认放行 | pending（仅当 p0_count>0 或审查表有 P0 时需要；用户确认后改为 **done** 才允许 commit）
- 提交代码确认：

## 验证记录

> commit Hook 要求：至少一行真实命令结果；若跳过验证，度量中 `verification_skipped=yes` 且说明列或 `验证跳过原因：` 非空。

| 命令/方式 | 结果 | 说明 |
| --------- | ---- | ---- |
|           |      |      |

- 验证跳过原因：

## 审查记录

| 等级 | 问题 | 处理状态 |
| ---- | ---- | -------- |
| P0   |      |          |
| P1   |      |          |
| P2   |      |          |

## 任务单回填

- 是否已回填：否
- 回填字段摘要：
- MCP 结果：

## Git 证据

- `git status` 摘要：
- `git diff` 摘要：
- 变更文件列表：
- Commit：未请求 / 等待确认 / 已完成
- Push/Merge/Rebase：未执行

## 可沉淀资产

- Skill：
- Pattern：
- Snippet：
- Rule：
- Template / Knowledge：

## 最终摘要

- 做了什么：
- 修改了哪些文件：
- 未验证项：
- 剩余风险：
- 下一步：
