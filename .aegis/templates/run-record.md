# Aegis 任务运行记录

> 文件路径：`.aegis/runs/<task_id>.md`（与 CLAUDE.md 同级）

## 基本信息

| 字段     | 内容                                                     |
| -------- | -------------------------------------------------------- |
| 任务编号 |                                                          |
| 入口     | `/do-today` / `/do-task` / `/create-feature` / `/hotfix` |
| 触发时间 |                                                          |
| 当前阶段 |                                                          |
| 操作者   |                                                          |

## 阶段状态

| 阶段           | 状态                               | 关键输出 |
| -------------- | ---------------------------------- | -------- |
| 拉取待办       | pending / done / skipped / blocked |          |
| 确认任务       | pending / done / skipped / blocked |          |
| 获取详情       | pending / done / blocked           |          |
| 需求清晰度检查 | pending / done / blocked           |          |
| 分解计划       | pending / done / blocked           |          |
| 用户确认计划   | pending / done / blocked           |          |
| 分类与记忆检索 | pending / done / skipped / blocked |          |
| 执行开发       | pending / done / blocked           |          |
| 验证结果       | pending / done / blocked           |          |
| 代码审查       | pending / done / blocked           |          |
| 回填任务单     | pending / done / blocked           |          |
| 可选提交       | pending / done / skipped / blocked |          |
| 经验提炼       | pending / done / skipped / blocked |          |

## 需求清晰度

| 等级    | 结论 |
| ------- | ---- |
| P0 阻断 |      |
| P1 风险 |      |
| P2 提醒 |      |

## 当前模式步骤

> 匹配到开发模式时由 Claude 自动填写，hooks 用此信息做路径约束。

- 模式：（无 / .claude/workflows/patterns/xxx.yml）
- 当前步骤：
- 允许路径关键词：
- 禁止路径关键词：
- 状态：pending / in-progress / done / skipped

## 用户确认记录

> Hook 只认本节文本，不认聊天内容。标 `done` 前须收到用户显式确认（「确认」「同意」「go」「继续」「按计划执行」等）。

- 任务选择确认：
- 需求假设确认：
- 开发计划确认：
- 用户确认计划 | pending（用户显式确认后改为 **done**，Hook 据此放行业务文件写入）
- 高风险已确认 | pending（涉及 SQL/生产配置/安全模块时填写，用户确认风险后改为 **done**）
- 提交代码确认：

## 验证记录

| 命令/方式 | 结果 | 说明 |
| --------- | ---- | ---- |
|           |      |      |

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

## 最终摘要

- 做了什么：
- 修改了哪些文件：
- 未验证项：
- 剩余风险：
- 下一步：
