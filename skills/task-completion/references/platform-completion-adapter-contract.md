# 任务完成 MCP 参数与顺序

按用户提供的接口定义，固定顺序：

1. `scripts/finish_task.py` → `finish_task`。
2. `scripts/submit_workload.py` → `submit_task_workload`。
3. `scripts/create_task.py` → `create_task`。

所有查询、回读通过 `scripts/query_task.py` 调用 `get_task_info/get_task_list`。不转网页、不先建开发任务，不由 Agent 直接调用 MCP。前一步失败时报告原文与续执行位置，不跨步。

## 参数映射

| 步骤 | 字段 |
| --- | --- |
| 完成 | `tproduct_id`、`task_nums`、数字 `real_workload`；可带 `description`，保留现有设计方案，不传 `suggestion` 覆盖 |
| 工时 | `workload_list[]` 中的 `work_date`、`task_number`、字符串 `real_workload`、字符串 `finish_percentage=100`、`description` |
| 开发任务 | `task_name`、`product_no`、`priority_name`、`task_type=2`、`assignee_id`，以及需求、前置设计任务、项目、版本、预估工时、完成时间、审核配置 |

`finish_task` 对开发/测试类任务不适用。设计开发严格匹配开启时，该完成接口可能拒绝；返回原文，不用网页替代，也不变更顺序。

默认设计当天总工时8小时。第一步携带工时，第二步仍调用工时接口，但用 `--hours-already-recorded` 扣除已核实入账总额。平台对同日工时累加；已入账8小时时第二步只追加0，更新进度和描述。零增量被拒绝时如实报告，不能为取得成功而重复追加8。没有工时明细不能当作未入账。

开发预估工时与设计填报分开。重跑先查询已有记录，仅续做未完成步骤，避免重复工时或开发任务。实际业务数据以平台回读为准，凭证不写入输出或文件。
