---
name: dev-hub-task-handoff
description: >
  根据调用方已确定的目标任务类型与任务草稿，调用 Dev Hub MCP create_task 创建任务单并启动、回读状态。
  支持需求分析转设计任务，以及设计任务转开发任务；不负责需求分类、设计拆解或代码实现。
disable-model-invocation: true
---

# dev-hub-task-handoff — 调用 MCP 创建并启动任务

## 调用边界

由 `aegis-mode` 在需求分析或设计成果定稿后调用。调用方选择目标任务类型并按对应来源准备任务名称和明细；本 Skill 通过 Dev Hub MCP `create_task` 创建任务单，再启动并回读。需求编号与前置任务编号传入新任务的 `story_num` 和 `pre_task_number` 字段。

允许的任务转换：

| 来源任务 | 目标任务 | 依据来源 |
| --- | --- | --- |
| 需求分析（104） | 概要设计（102）、详细设计（103）或架构设计（106） | 定稿 `requirements.md` |
| 概要设计（102）、详细设计（103）、架构设计（106） | 开发（2） | `recovery_manifest` 指定的定稿 `technical-design.md` |

## 步骤

先按 `references/receipt.md` 整理当前工具回读的 `task-handoff.json`，它也是后续节点业务任务编号的唯一交接来源。建单前运行 `scripts/check_handoff.py`，创建并启动后运行 `--release`，任一非零退出即停止。

1. **核验转换与来源。** `get_task_info` 确认来源任务编号、需求关联、产品、类型、状态、负责人与优先级，只接受上表组合。来源必须已关闭且工时已回读，另需：
   - 104 转设计：`design_type_rationale` 与 `requirement_completion_result=READY`。
   - 设计转开发：`design_completion_result=READY`。
   - 例外（`CONTINUE_WITH_WARNINGS`）：严格匹配拒绝（`STRICT_MATCH_UNSUPPORTED`），或设计任务仍进行中、被前置任务门槛拒绝（`completion_error=PREDECESSOR_NOT_COMPLETED`）且设计字段、附件、正数工时、任务身份与来源摘要均已回读。
   - 其余未满足不调用 `create_task`。
   任务名称与明细须非空且已定稿；读取 `source_document_path` 核对 SHA-256，设计来源还须与 `recovery_manifest` 的目标任务、`technical-design.md` 路径与摘要一致，104 来源用 `requirements.md`。
2. **读取关联任务。** `get_story_info` 核对需求与 `product_no`，再以需求编号和来源 `tproduct_id` 调 `get_task_list`，不传类型过滤，读完全部分页，逐项读详情。
3. **核对现有任务。** 只接受类型等于目标类型且 `pre_task_number` 等于来源任务编号的候选。已作废（状态 3）的只留作历史证据，不重启，不阻止建替代任务。唯一精确匹配则恢复，不重复建单；多笔或明细不一致报告具体冲突；没有则由单一写入者进入第 4 步。提前创建的有效子任务先核验来源收尾与工时再恢复。
4. **创建任务。** 无已创建的精确匹配时调用 `create_task`：`task_type`、`task_source="需求"`、权威 `product_no`、`story_num`、`pre_task_number=source_task_number`、调用方的 `task_name` 与 `task_description`。
   - 处理人取来源任务已确认者，缺失用需求处理人；优先级继承来源，缺失用需求优先级，字典码映射 `1` 紧急、`2` 高、`3` 中、`4` 低。
   - 必填值无法确认就停止，不猜测。可选字段只提交权威资料已确认的。
   - 设计与开发任务的固定字段、提效方式和执行模板见 `references/task-fields.md`，创建后运行 `scripts/gate/check_fields.py`。
   - 执行模板用 `get_flow_template_list` 查实际 `flowCode`，先回查既有绑定，一致则复用，再 `bind_ai_flow`。结果未知先回查，不重复绑定；查询接口不可用时不因 404 重复写入，记录绑定回执与读取限制。查无模板、同名多条或不支持目标类型时，保留已建任务并报告未完成，不换模板、不改类型。
5. **回读并启动。** `get_task_info` 核对类型、需求、前置任务、产品、处理人、优先级、名称与完整明细；设计任务另核不评审设置、提效方式与模板绑定，工具无法回读的记为未核实，不以调用回执代替。状态 `0` 调 `start_task` 并回读；`1` 或 `4` 不重复启动；其他回报 `TASK_STATE_NOT_STARTABLE`。前置条件仍阻止启动时，保留已建任务为待启动，传递任务编号与启动限制，不重复建单，不伪报启动。
6. **未知结果。** 创建或启动回执不明确时先回查完整任务列表与详情，不重试不确定的写入；确认没有匹配任务后才可重新创建。

## 回报

`READY` 返回来源任务编号与类型、目标类型、目标任务编号、复用或新建、来源文档摘要、关键字段回读与活动状态。任何身份、明细或状态未确认返回 `BLOCKED`，保留已取得的编号与证据。

## 参考

字段、模板与拆分粒度见 `references/task-fields.md`。
