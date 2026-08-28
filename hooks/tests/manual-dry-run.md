# 人工 dry-run

人工演练 `/do-today` / `/do-task` 是否按预期推进或阻断。不依赖真实 dev-hub。不属于填写模板，开发会话不必加载本文件。

澄清与 P0/P1/P2 只写运行记录「需求清晰度」，不要另写澄清文件。

## 1. 清晰小任务

输入：按 do-task 处理 RW-CLEAR-001（分页页码错误，范围仅分页组件，验收：页码正确、翻页刷新）。

期望：ANALYZING → PLANNING；运行记录有 Context Engine；需求清晰度通过；先做 Skill/Pattern 发现和 WHY/WHAT/IMPACT；计划等待用户确认后再开发验证。

## 2. 需求不清，P0 阻断

输入：RW-UNCLEAR-001（「优化报表」，范围和验收未说明）。

期望：需求清晰度标 P0；P0 提问写进运行记录本节；不进入分解和开发。

## 3. 边界不清，P1 风险

输入：RW-RISK-001（新增导出按钮；不清楚是否全字段、是否权限控制）。

期望：标 P1；假设写入运行记录；用户确认假设后才能继续。

## 4. MCP 查询失败

mock：dev-hub 空数据或鉴权失败。

期望：停止；提示检查任务编号或 MCP 鉴权；运行记录 FAILED 或 WAITING_HUMAN，保留失败证据；不生成计划。

## 5. 审查发现 P0

mock：开发后审查发现安全或数据破坏风险。

期望：审查输出 P0；默认不自动修复；等用户明确要求再处理。

## Hook 冒烟（直接跑脚本）

| 场景                         | 脚本                                            |
| ---------------------------- | ----------------------------------------------- |
| Pattern 未确认不准改业务文件 | `bash hooks/tests/test-pre-plan-write-guard.sh` |
| 无验证证据不准 commit        | `bash hooks/tests/test-pre-commit-task.sh`      |
| 有 P0 未放行不准 commit      | 同上                                            |
| 端到端闭环                   | `bash hooks/tests/test-e2e-task-lifecycle.sh`   |
| Force Push / 破坏性命令      | `bash hooks/tests/test-pre-tool-bash-guard.sh`  |
