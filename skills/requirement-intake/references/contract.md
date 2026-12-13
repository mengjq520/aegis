## 执行上下文

开始写入前，把已知资料整理成以下单一上下文；未知值保持缺失，不用猜测填充：

```text
RequirementTaskContext = {
  requirement: { number, product_no, tproduct_id, project_no?, summary, acceptance_criteria },
  intent: "consult" | "execute",
  assignment: { assignee_id, priority_name },
  linked_task: { number?, type?, status?, source: "current_workflow" | "requirement_analysis", detail?, description_origin? },
  evidence: { query_receipt?, create_receipt?, start_receipt?, readback? },
  outcome: "UNDERSTOOD" | "READY_TO_CREATE" | "READY_TO_START" | "STARTED" | "BLOCKED"
}
```

`intent=consult` 时不写 Dev Hub。后续步骤只沿着 `READY_TO_CREATE → READY_TO_START → STARTED` 推进；任一
必要资料缺失、候选不唯一、并发 intake 或工具结果未知时转为 `BLOCKED`，保留已有证据，不重复执行不确定的写入。
## 身份与并发

有当前任务先核对关联，必须传完整任务详情及描述来源，纯分析可沿用其他任务作为只读上下文。正式接入、关闭需求分析及派生设计任务限 104。显式提供的非 104 任务不得替换、重启或另建，报告类型不符。关联不符报 CURRENT_TASK_MISMATCH。缺当前任务才分页找唯一 104，候选不唯一或查不全均阻塞。单写者在创建前再次查重，不能保证原子去重。结果未知回查详情，无法确认报 CREATE_RESULT_UNKNOWN。

create_task 使用 task_type=104、task_source=需求、story_num、product_no、assignee_id、priority_name、task_name、task_description。描述含范围和验收条件。状态 0 可启动，1 或 4 复用，2 只恢复，作废不启动。任务历史与实际描述须区分本次摘要派生内容。
## MCP 操作

| 目的 | Dev Hub MCP | 核验重点 |
| --- | --- | --- |
| 读取需求 | `get_story_info` | 需求编号与产品归属 |
| 查找关联任务 | `get_task_list` | `req_num`、`tproduct_id`、`types: "104"`、`page_num`、`page_size`；取全分页 |
| 核对任务 | `get_task_info` | 任务类型、关联需求、编号与状态 |
| 建立需求分析任务 | `create_task` | 类型 `104`，用 `product_no` 并关联原需求 |
| 启动待启动任务 | `start_task` | 使用已核实任务编号 |

不要用创建需求分析任务的结果代替启动回执，也不要用启动工具返回成功代替状态回读。
