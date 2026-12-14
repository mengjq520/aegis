# 建单判定规则

由 `dev-hub-task-handoff` 使用。步骤在 SKILL.md，本文件只定义条件与取值。

## 放行条件

来源任务必须已关闭且工时已回读，另需：

- 104 转设计：`design_type_rationale` 与 `requirement_completion_result=READY`。
- 设计转开发：`design_completion_result=READY`。
- 例外（`CONTINUE_WITH_WARNINGS`）：严格匹配拒绝（`STRICT_MATCH_UNSUPPORTED`），或设计任务仍进行中且被前置任务门槛拒绝（`completion_error=PREDECESSOR_NOT_COMPLETED`），并且设计字段、附件、正数工时、任务身份与来源摘要均已回读。
- 其余未满足不调用 `create_task`。

## 复用判定

- 候选类型等于目标类型，且 `pre_task_number` 等于来源任务编号。
- 已作废（状态 3）的只留作历史证据，不重启，不阻止建替代任务。
- 多笔或明细不一致，报告具体冲突，不建单。
- 提前创建的有效子任务，先核验来源收尾与工时再恢复。

## 字段取值

- 处理人：取来源任务已确认者，缺失用需求处理人。
- 优先级：继承来源，缺失用需求优先级；字典码 `1` 紧急、`2` 高、`3` 中、`4` 低。
- 必填值无法确认就停止，不猜测。可选字段只提交权威资料已确认的。

## 状态码

- `TASK_STATE_NOT_STARTABLE`：任务状态既非待启动也非活动。
- `BLOCKED`：身份、明细或状态未确认。
- 前置条件仍阻止启动：保留已建任务为待启动，传递任务编号与启动限制，不重复建单，不伪报启动。
