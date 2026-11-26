# Aegis 任务运行记录

> 运行记录空白件。如何新建见 AEGIS RUN-RECORD。`COMPLETED` 且完成日早于今天的记录，由 SessionStart 移到 `runs/archive/`。`FAILED` 不归档。

## 基本信息

| 字段     | 内容                                                                                   |
| -------- | -------------------------------------------------------------------------------------- |
| 任务编号 |                                                                                        |
| 入口     | `/do-today` / `/dev-hub` / `/design-task` / `/do-task` / `/create-feature` / `/hotfix` |
| 触发时间 |                                                                                        |
| 完成时间 |                                                                                        |
| 任务状态 | PENDING                                                                                |
| 当前阶段 |                                                                                        |
| 风险等级 | LOW / MEDIUM / HIGH                                                                    |
| 操作者   |                                                                                        |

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
| 工时填报        | pending / done / skipped / blocked |          |
| 经验提炼        | pending / done / skipped / blocked |          | <!-- COMPLETED 须 done 或 skipped+原因；FAILED 只能 done -->
| 设计确认        | pending / done / skipped / blocked |          |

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

> 「匹配 Skill」只写 Skill 名，按本任务 `raw/<id>/trace.jsonl` 回写；禁止写六类分类。

- 匹配 Skill：
- 匹配 Pattern：
- 建议 Agent：
- 使用 MCP/Tool：
- 未匹配 Skill 原因：
- WHY：
- WHAT：
- IMPACT（文件/模块/接口/数据/兼容性/安全/回滚）：
- 步骤依赖与可并行项：

## 变更契约

> 当前任务的轻量契约，不替代 `AGENTS.md` 或正式设计。无独立验收条款时填写「AC 跳过原因」。复杂/高风险任务的正式设计仍走 `/design-task`。验收标准必须是旁人能判对错的完成定义，禁止只写「正确 / 正常 / 完善 / 待定」。

| 字段         | 内容                                  |
| ------------ | ------------------------------------- |
| 当前行为     |                                       |
| 期望变化     |                                       |
| 范围         |                                       |
| 非目标       |                                       |
| 验证 Profile | standard / tdd / hotfix / integration |

- AC 跳过原因：

### 验收条款

| ID  | 验收标准 | 验证方式 |
| --- | -------- | -------- |
|     |          |          |

## 计划步骤

> 每步至少引用一条 `AC-n`。hotfix 也须有一行覆盖对应 AC。

| 步骤 | 内容 | 覆盖 AC | 状态 |
| ---- | ---- | ------- | ---- |
|      |      |         |      |

## 需求清晰度

> 任务详情不满足开发前置条件时填本节，不另写澄清文件，不进入开发。存在 P0 时必须停止。提问：一次只问 1 题，选项必须编号（1/2/3…），禁止只写「是/否」。P2 只记录不抢问。start_task 由 decompose-story G0 处理。信息够起步但仍有 2+ 未决分支：填「决策对齐」，走 grilling，不在本节拍板。

| 等级    | 是否允许继续 | 原因摘要 |
| ------- | ------------ | -------- |
| P0 阻断 | 是 / 否      |          |
| P1 风险 | 是 / 否      |          |
| P2 提醒 | 是           |          |

### P0 提问

> 目标、核心范围或验收标准缺失时填写。补齐后的验收标准编号为 AC-n。

| 缺失信息 | 需要谁确认 | 建议提问 |
| -------- | ---------- | -------- |
|          |            |          |

### P1 假设

> 主路径可判断，但边界、数据样例或依赖不清时填写。用户确认前不得把假设当事实。

| 影响范围 | 风险 | 需要用户确认 |
| -------- | ---- | ------------ |
|          |      |              |

### P2 提醒

| 后续关注点 |
| ---------- |
|            |

## 决策对齐（grilling）

> 计划确认前的可选决策树闭合；不代替「用户确认计划」。无开放分支时标 skipped。

- 状态：pending / done / skipped / blocked
- 已闭合：
- 共享理解确认：pending / done
- 隔离探索：skipped / 用户确认后 done（仅 2+ 方案且用户明确要求时，另开 git worktree + 独立运行记录；原业务工作树不得并行第二个执行 Workflow）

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
- 设计方案确认：
- 用户确认计划 | pending（用户显式确认后改为 **done**，Hook 据此放行业务文件写入）
- 高风险已确认 | pending（涉及 SQL/生产配置/安全模块时填写，用户确认风险后改为 **done**）
- Pattern 选用确认 | pending（采用 / 不采用 + pattern 名；未确认不得开发）
- P0已确认放行 | pending（仅当 p0_count>0 或审查表有 P0 时需要；用户确认后改为 **done** 才允许 commit）
- 提交代码确认：

## 验证记录

> commit Hook 要求：至少一行真实命令结果；若跳过验证，度量中 `verification_skipped=yes` 且说明列或 `验证跳过原因：` 非空。
> 每条 `AC-n` 至少对应一行；一条证据可覆盖多条 AC。

| AC  | 命令/方式 | 结果 | 说明 |
| --- | --------- | ---- | ---- |
|     |           |      |      |

- 验证跳过原因：

## 审查记录

| 等级 | 问题 | 处理状态 |
| ---- | ---- | -------- |
| P0   |      |          |
| P1   |      |          |
| P2   |      |          |

### AC 覆盖审查

> 每个 `AC-n` 一行。结论只允许：覆盖 / 偏离 / 未验证 / 未涉及。偏离须在处理状态写已修复或已放行，否则不得完成。

| AC  | 结论 | 证据 | 处理状态 |
| --- | ---- | ---- | -------- |
|     |      |      |          |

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

## 长期文档回写

> 仅当变更影响项目长期事实（技术栈、模块边界、公共接口、构建命令、部署方式）时必须更新对应文档；否则标否。

- 影响长期事实：是 / 否
- 已更新文件：
- 跳过原因：

## 反馈回写

> 故障、验证失败、审查发现、用户变更或生产指标，必须回到本次变更契约、长期文档或另开任务。禁止只修代码不改口径。无此类来源时标「无」。hotfix 来源不能为无。

- 反馈来源：无 / 故障 / 验证失败 / 审查发现 / 用户变更 / 生产指标
- 来源说明：
- 回写动作：无 / 已纳入本次变更契约 / 已更新长期文档 / 已另开任务
- 回写位置：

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
