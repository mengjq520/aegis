---
name: requirement-intake
type: skill
description: >
  在需求理解阶段将已确认的 Dev Hub 需求转成可追踪的需求分析任务，并按用户当前执行意图
  建立或启动任务。用于全流程交付、需求澄清后进入正式执行、用户要求立项/启动需求分析任务，
  或提供 Dev Hub 需求编号并要求开始处理时。纯咨询、只需分析需求而不进入 Dev Hub 执行，或
  缺少关联需求和必要责任信息时，不创建任务。
disable-model-invocation: true
version: 1.0.0
status: candidate
responsibility: 将已理解的 Dev Hub 需求关联到唯一需求分析任务，并按执行意图启动
targets: [claude, codex]
tier: core
risk: medium
triggers:
  - 在需求理解后建立或启动 Dev Hub 需求分析任务
  - 用户提供需求编号并要求开始处理、启动需求分析或进入正式执行
  - 端到端交付流程的需求理解已完成并进入 Dev Hub 任务阶段
dependencies:
  mcp:
    - dev-hub
inputs:
  - name: requirement_context
    required: true
    description: 已理解的需求摘要、目标、验收条件、Dev Hub 需求编号及权威产品标识
  - name: execution_intent
    required: true
    description: 是否进入 Dev Hub 正式执行；从当前请求判断，不把纯咨询升级为执行
  - name: task_assignment
    required: false
    description: 需求分析任务所需处理人、优先级及项目资料；仅使用明确信息或需求详情中的权威字段
  - name: current_task_number
    required: false
    description: 当前 Dev Hub 流程已关联的任务编号；存在时优先核验并启动该任务，避免另建重复任务
outputs:
  - name: intake_result
    format: inline report
    description: 需求编号、复用或新建的任务编号、任务状态、MCP 回执与回读证据，或阻塞原因
boundaries:
  - 只为已存在且可读取的 Dev Hub 需求建立需求分析任务，不创建新的需求单
  - 纯咨询或未表达正式执行意图时只完成需求理解，不写入 Dev Hub
  - 不猜测产品编号、处理人、优先级、任务编号或需求归属
  - 流程提供当前任务编号时先核验该任务与需求的关联；有效当前任务优先作为交付任务，不额外创建类型 104 任务
  - 未提供当前任务编号时，只复用唯一且关联一致的现有需求分析任务；多个候选时停止并回报
  - 同一需求的建单过程按单一写入者执行；发现另一条并行 intake 正在处理时停止，Dev Hub MCP 未提供原子去重键
  - 创建结果未知时先查询确认，不直接重试创建
  - 仅将待启动任务设为进行中；已启动任务不重复启动，已完成或已作废任务不重启
  - MCP 回执和任务详情回读不一致时标记 BLOCKED，不报告启动成功
failure_codes:
  - code: EXECUTION_NOT_REQUESTED
    meaning: 用户只要求咨询或分析，尚未要求进入 Dev Hub 正式执行
  - code: REQUIREMENT_NOT_FOUND
    meaning: 无法通过 Dev Hub 读取已存在需求或无法确认需求编号
  - code: TASK_INPUT_INCOMPLETE
    meaning: 创建任务所需产品、处理人、优先级或任务描述无法从权威资料确定
  - code: TASK_MATCH_AMBIGUOUS
    meaning: 找到多个可能复用的需求分析任务，无法安全选定唯一任务
  - code: CURRENT_TASK_MISMATCH
    meaning: 流程提供的当前任务不存在或未关联到该需求
  - code: CONCURRENT_INTAKE
    meaning: 同一需求已有另一条建单流程并行执行，无法保证不会重复创建
  - code: CREATE_RESULT_UNKNOWN
    meaning: 创建任务调用结果不确定，回查后仍无法确定任务是否已建立
  - code: TASK_STATE_NOT_STARTABLE
    meaning: 任务已完成、已作废或当前状态不允许启动
  - code: START_RESULT_UNKNOWN
    meaning: 启动调用结果不确定，任务状态回读仍无法确认
  - code: MCP_UNAVAILABLE
    meaning: Dev Hub MCP 不可用或必要查询失败
gates:
  - requirement-linked-task
  - execution-intent
  - read-after-write
tags: [requirement, dev-hub, task-intake]
updated: 2026-12-12
---

# requirement-intake — 建立并启动需求分析任务

## 调用边界

由 `aegis-mode` 在已判定为 Dev Hub 正式交付的需求理解阶段调用。此 Skill 只处理需求分析的入场，返回 `STARTED` 后交回 Dev Hub intake Playbook 继续执行需求定稿、关闭、工时和设计建单；`STARTED` 不代表需求阶段完成。调查、咨询、原型等没有 Dev Hub 工作项的路径不得调用。本 Skill 负责核验当前任务或准备需求分析任务，不代替需求理解、任务分解、版本基线准备或后续开发 Workflow。需求文档结构以 `references/requirements-template.md` 为唯一模板，格式检查使用 `scripts/check_requirements.py`；需求分析内容与定稿规则由 `aegis-mode/playbooks/dev-hub-intake.md` 执行。模板固定为执行摘要与就绪门控加 1—13 章：第 1—9、11 章只写业务语义、规则、数据契约和外部可见行为；现状代码、类/方法/行号及代码基线只写第 10 章。跨章引用使用“编号(3~6字短名)”，置信度在结论出现处标注 `[推断]`、`[假设:Q-x(短名)]` 或 `[阻塞:Q-x(短名)]`；权威事实附简短来源，高危精确值必须有出处。表格最多 5 列，复杂规则与公式移出表格；不复制需求单口语原文、不编造缺失事实。第 6、7、8 章不涉及时保留章节并说明依据。

用户只问需求含义、方案或可行性时，完成所需分析后停止，不调用写入工具。用户明确要开始处理，或
当前全流程已进入正式交付阶段时，继续建立或启动任务。把“建立任务”和“启动任务”视为两个不同的
Dev Hub 状态动作；只有后续需要实际执行时才调用 `start_task`。

## 执行上下文

开始写入前，把已知资料整理成以下单一上下文；未知值保持缺失，不用猜测填充：

```text
RequirementTaskContext = {
  requirement: { number, product_no, tproduct_id, project_no?, summary, acceptance_criteria },
  intent: "consult" | "execute",
  assignment: { assignee_id, priority_name },
  linked_task: { number?, type?, status?, source: "current_workflow" | "requirement_analysis" },
  evidence: { query_receipt?, create_receipt?, start_receipt?, readback? },
  outcome: "UNDERSTOOD" | "READY_TO_CREATE" | "READY_TO_START" | "STARTED" | "BLOCKED"
}
```

`intent=consult` 时不写 Dev Hub。后续步骤只沿着 `READY_TO_CREATE → READY_TO_START → STARTED` 推进；任一
必要资料缺失、候选不唯一、并发 intake 或工具结果未知时转为 `BLOCKED`，保留已有证据，不重复执行不确定的写入。

## 步骤

1. **确认执行意图。** 从当前请求判断用户是否要将需求正式交给 Dev Hub 跟踪。不要因为需求内容完整就自动
   把咨询变成执行。没有正式执行意图时，输出需求理解结果并以 `UNDERSTOOD` 结束。
2. **确认需求记录。** 需要执行时，使用 `get_story_info` 按需求编号读取权威需求详情。确认需求编号、创建任务用的
   `product_no`、查询列表用的技术产品编号 `tproduct_id`、项目（如有）、标题／描述及处理人／优先级等可用字段。
   两种产品编号用途不同，不可互相替代。无法确认需求存在或归属时停止。
3. **优先核验当前流程任务。** 若调用方提供 `current_task_number`，先用 `get_task_info` 读取该任务，并确认任务编号、
   关联需求与实际状态。关联一致时将它标为 `current_workflow` 任务，不要求它必须是类型 `104`，也不另建需求分析任务。
   关联不一致或无法确认时以 `CURRENT_TASK_MISMATCH` 阻塞，不得静默改用其他任务。
4. **没有当前流程任务时查找可复用需求分析任务。** 使用 `get_task_list` 以 `req_num`、技术产品编号 `tproduct_id`、`types: "104"`、
   `page_num: 1`、`page_size: 60` 查询关联任务。若结果显示多页，逐页取完再判断候选；若无法查全，停止创建并报告阻塞。
   用 `get_task_info` 核对候选。
   只复用唯一、关联需求一致、类型为需求分析（任务类型 `104`）的任务。多个候选、关联不符或无法确定类型时停止；
   不以标题相似度代替关联关系。
5. **建立缺少的需求分析任务。** 仅在没有当前流程任务，也没有可复用需求分析任务时建单。建单采用单一写入者：
   不要将同一需求的 intake 并行委派或在多个会话同时执行。
   在调用前再查一次关联任务；若发现另一条流程可能正在建单，停止并以 `CONCURRENT_INTAKE` 回报。Dev Hub MCP
   没有提供原子去重键，因此这只能缩小并发竞态窗口，不能保证平台层面的 exactly-once 创建。只有没有可复用任务且
   创建字段齐备时才调用 `create_task`。使用任务类型 `104`、
   任务来源“需求”，并关联原需求编号。任务名称清楚表达需求分析目标；任务描述记录已确认的需求摘要、范围和验收条件。
   `product_no`、`assignee_id`、`priority_name` 与关联需求为必填，优先从 Dev Hub 详情取得；无法确定时停止，不虚构默认值。
   不将用户未提供且平台未返回的估时、日期、模块、责任人或评审配置编造成已确认资料。
6. **核实创建结果。** 从 `create_task` 回执读取任务编号。若回执未明确给出编号或调用结果未知，先按需求编号回查任务列表，
   再逐个读取候选任务详情。确认唯一任务后才继续；回查仍无法确认时以 `CREATE_RESULT_UNKNOWN` 结束，禁止直接重试创建。
7. **启动任务。** 正式 Dev Hub 交付路径必须使已核验的当前任务进入活动状态。任务状态为待启动（状态码 `0`）时调用
   `start_task`，然后用 `get_task_info`
   回读状态。若任务已进行中（状态码 `1`）或开发中（状态码 `4`），不重复启动并按当前活动状态继续。已完成、已作废或
   其他不可安全判定的状态不重启，回报阻塞并保留任务编号。
8. **交接后续流程。** 只有任务编号及任务详情已核对、状态已回读为活动（状态码 `1` 进行中或 `4` 开发中）时，才输出
   `STARTED` 并交给 `aegis-mode` 选择的 Playbook 继续。之后若需要目标代码基线，由调用方把需求编号、任务编号和目标版本
   交给 `version-baseline`；本 Skill 不切换 Git 仓库。

## MCP 操作

| 目的 | Dev Hub MCP | 核验重点 |
| --- | --- | --- |
| 读取需求 | `get_story_info` | 需求编号与产品归属 |
| 查找关联任务 | `get_task_list` | `req_num`、`tproduct_id`、`types: "104"`、`page_num`、`page_size`；取全分页 |
| 核对任务 | `get_task_info` | 任务类型、关联需求、编号与状态 |
| 建立需求分析任务 | `create_task` | 类型 `104`，用 `product_no` 并关联原需求 |
| 启动待启动任务 | `start_task` | 使用已核实任务编号 |

不要用创建需求分析任务的结果代替启动回执，也不要用启动工具返回成功代替状态回读。

## 回报

简洁回报：需求编号、任务编号、任务是复用或新建、启动前后状态、关键 MCP 回执／回读证据、并发限制，以及 `STARTED` 或 `BLOCKED`。
若未进入执行，说明为 `UNDERSTOOD`，不暗示 Dev Hub 已建立任务。
