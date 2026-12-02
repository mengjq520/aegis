---
name: dev-hub-task-handoff
type: skill
description: >
  根据调用方已确定的目标任务类型与任务草稿，调用 Dev Hub MCP create_task 创建任务单并启动、回读状态。
  支持需求分析转设计任务，以及设计任务转开发任务；不负责需求分类、设计拆解或代码实现。
disable-model-invocation: true
version: 1.0.0
status: candidate
responsibility: 按允许的任务类型转换调用 Dev Hub MCP 创建子任务并确认其处于活动状态
targets: [claude, codex]
tier: core
risk: high
triggers:
  - 需求分析成果定稿后，调用方已选择设计任务类型并准备任务草稿
  - 设计方案写回并核验后，调用方已按技术方案准备开发任务草稿
dependencies:
  mcp:
    - dev-hub
inputs:
  - name: source_task_number
    required: true
    description: 当前需求分析或设计来源任务编号
  - name: source_task_type
    required: true
    description: 来源任务类型；104、102、103 或 106
  - name: target_task_type
    required: true
    description: 目标任务类型；104 来源选 102/103/106，设计来源选 2
  - name: task_name
    required: true
    description: 调用方根据权威需求或技术方案准备的目标任务名称
  - name: task_description
    required: true
    description: 调用方根据权威来源拆解的目标任务明细
  - name: source_document_path
    required: true
    description: 已定稿来源文档绝对路径；104 来源为 requirements.md，设计来源为 technical-design.md
  - name: source_document_sha256
    required: true
    description: 来源文档已核验的 SHA-256
  - name: recovery_manifest
    required: false
    description: 设计来源交接时必需；须与 technical-design.md 路径及摘要一致
  - name: requirement_completion_result
    required: false
    description: 104 转设计时必需；document-delivery 返回 READY，包含需求分析任务关闭及工时入账回读证据
  - name: design_completion_result
    required: false
    description: 设计转开发时必需；document-delivery 返回 READY，或因前置任务未完成拒绝关闭时返回 CONTINUE_WITH_WARNINGS，且设计字段、附件和正数工时已回读
  - name: design_type_rationale
    required: false
    description: 104 转设计任务时，调用方选择 102/103/106 的依据
outputs:
  - name: handoff_result
    format: inline report
    description: 来源任务、目标类型、复用或新建任务、字段回读、启动状态及 READY / BLOCKED
boundaries:
  - 仅允许任务转换 104→102/103/106 及 102/103/106→2
  - 调用方负责判断设计类型与拆解任务明细；本 Skill 只处理 Dev Hub 任务事务
  - 104 来源使用定稿 requirements.md；设计来源使用 recovery_manifest 指定的 technical-design.md
  - 不执行 AI 编码、代码测试、版本准备、设计字段回填或来源任务完成
  - 没有有效的精确匹配子任务时调用 `create_task` 创建目标任务单；`story_num` 与 `pre_task_number` 是新任务字段，不以关联既有需求或任务代替建单
  - 恢复时复用唯一、类型和明细完全匹配的有效子任务；已作废任务不参与复用；多个候选或详情不一致时停止
  - 创建前查询完整关联任务列表；Dev Hub 无原子去重键，必须由单一写入者执行
  - 创建结果未知时先回查，不盲目重试
  - 启动前回读任务身份与明细；待启动时启动，活动任务不重复启动
  - 来源摘要不匹配、草稿明细与既有任务不一致或必填资料无法确认时停止，不覆盖既有任务内容
  - 来源设计任务因前置任务未完成而无法关闭时，仅在设计字段与 technical-design.md 附件已回读为 READY、正数工时已独立登记并回读、任务身份及来源摘要一致时，接受 CONTINUE_WITH_WARNINGS 并继续建单；回执使用 completion_error=PREDECESSOR_NOT_COMPLETED，其他关闭失败不走此例外
failure_codes:
  - code: TASK_TRANSITION_INVALID
    meaning: 来源任务类型与目标任务类型不符合允许的转换
  - code: SOURCE_TASK_INVALID
    meaning: 来源任务不存在或需求／产品关联无法确认
  - code: SOURCE_DOCUMENT_MISMATCH
    meaning: 来源文档路径、摘要或 recovery_manifest 不一致
  - code: TASK_DRAFT_INCOMPLETE
    meaning: 目标任务名称或明细为空、未定稿或不具可执行性
  - code: TASK_MATCH_AMBIGUOUS
    meaning: 存在多个前置任务关联匹配的目标任务
  - code: TASK_DETAILS_DIVERGED
    meaning: 唯一既有目标任务的明细与本次核验草稿不同
  - code: TASK_INPUT_INCOMPLETE
    meaning: 产品、处理人或优先级等必填字段无法从权威资料确认
  - code: CONCURRENT_HANDOFF
    meaning: 另一执行者可能正在为同一来源任务建单
  - code: CREATE_RESULT_UNKNOWN
    meaning: 创建结果未知且回查无法确认
  - code: TASK_STATE_NOT_STARTABLE
    meaning: 目标任务已完成、已作废或状态不允许启动
  - code: START_RESULT_UNKNOWN
    meaning: 启动结果回读仍无法确认
  - code: MCP_UNAVAILABLE
    meaning: Dev Hub 查询或写入工具不可用
gates:
  - task-transition-confirmed
  - source-and-draft-confirmed
  - predecessor-idempotency
  - read-after-write
tags: [dev-hub, task-handoff]
updated: 2026-12-02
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

先按 `references/receipt.md` 整理当前工具回读的 `task-handoff.json`。建单前执行 `scripts/check_handoff.py`，非零退出即停止建单；创建与启动后执行 `--release`，非零退出即停止阶段放行。该回执也是后续节点业务任务编号的唯一交接来源。


1. **核验转换与来源。** 调用 `get_task_info` 确认来源任务编号、需求关联、产品标识、类型、状态及负责人／优先级。仅接受上表中的来源／目标组合；104 转设计任务时还须提供 `design_type_rationale` 与 `requirement_completion_result=READY`，核实来源 104 已关闭且工时已登记并回读；关闭明确为 STRICT_MATCH_UNSUPPORTED 时接受 CONTINUE_WITH_WARNINGS 并继续建单；其余未满足时不建单。设计转开发时，通常要求 `design_completion_result=READY`、来源设计任务已关闭且工时已登记并回读。若设计任务状态仍为进行中，仅接受已核实的前置任务门槛拒绝：`design_completion_result=CONTINUE_WITH_WARNINGS`、`completion_error=PREDECESSOR_NOT_COMPLETED`，且设计字段、附件、正数工时、任务身份与来源摘要均已回读；严格匹配拒绝仍按原有例外处理。其他未满足条件时不调用 `create_task`。确认任务名称和明细非空且已定稿。读取 `source_document_path` 并核对 SHA-256；设计来源还须确认 `recovery_manifest` 中目标任务、`technical-design.md` 路径及摘要一致。104 来源使用 `requirements.md`。
2. **读取关联任务。** 调用 `get_story_info` 核对需求与 `product_no`，再以需求编号及来源任务 `tproduct_id` 调用 `get_task_list`，不传任务类型过滤并读完全部分页。逐项读取候选任务详情，只接受类型等于 `target_task_type` 且 `pre_task_number` 等于来源任务编号的任务。
3. **核对现有任务。** 按目标类型与来源前置任务筛选，已作废（状态 3）任务仅保留为历史证据，不重启、不作为可复用候选，也不阻止创建替代任务。对其余候选核对需求、类型、前置任务与明细；唯一精确匹配时恢复该任务，不重复建单；多笔或明细不一致时报告具体冲突。没有可复用任务时由单一写入者进入创建步骤。历史上提前创建的有效子任务，先核验来源收尾与工时，再继续恢复。

4. **调用 MCP 创建目标任务。** 无上一轮已创建的精确匹配结果时，必须调用 Dev Hub MCP `create_task`，传入 `task_type=target_task_type`、`task_source="需求"`、权威 `product_no`、`story_num`、`pre_task_number=source_task_number`，并提交调用方提供的 `task_name` 与 `task_description`。处理人优先使用来源任务已确认的处理人；缺失时用权威需求处理人。优先级继承来源任务，缺失时用需求优先级，并将字典码映射为 `1` 紧急、`2` 高、`3` 中、`4` 低。必填值无法确认时停止，不猜测。只提交权威资料已确认的项目、版本等可选字段。
   **设计任务创建字段。** 目标类型为 102／103／106 时，传 `is_review=0`、`review_remark="按用户指定采用 Aegis 技术方案设计流程，本任务不单独发起评审。"`、`efficiency_type_name="aigcDesignOtherTools"`（AIGC-设计出码【其他工具】）。这些字段属于用户已指定的建单要求，不作为未确认可选字段省略，也不据此改变任务的纯设计范围。

   **选择设计执行模板。** 建单并取得任务编号后，查询当前产品 `get_flow_template_list`，按名称精确选择 `Aegis ·【设计】技术方案设计`（界面的“推荐”是展示标记）。以查询回执中的实际 `flowCode` 调用 `bind_ai_flow(entityType="TASK", bizNos=<新设计任务编号>, productNo=<当前产品编号>, flowCode=<已核实编码>)`。这是任务执行模板绑定，不写入 `module_name`。先回查既有绑定，一致则复用；调用结果未知先回查，不重复绑定。查无模板、同名多条或绑定不支持目标类型时，保留已建任务并报告字段／模板未完成，不改任务类型或擅换模板。当前 CP-S001373-6.5 的查询显示该名称模板仅列适配 102；103／106 的实际绑定支持须单独核验，不能假定已支持。

   **开发任务提效方式与执行模板。** 目标类型为开发（2）时，创建任务必须传 `efficiency_type_name="AIGC-开发辅助【其他工具】"`；随后通过 `get_task_list` 回读代码 `aigcAssistOtherTools`。建单后查询当前产品 `get_flow_template_list`，精确选择 `Aegis ·【开发】常规需求开发`，确认 `taskTypes` 包含 `2` 后以实际 `flowCode` 调用 `bind_ai_flow(entityType="TASK", bizNos=<开发任务编号>, productNo=<产品编号>, flowCode=<已核实编码>)`。先检查既有执行记录可查询时是否已绑定；查询接口不可用时，不因 404 重复写入，依据本次 `bind_ai_flow` 成功回执记录绑定结果及读取限制。开发任务统一用该模板；不得改绑安全或其他模板。

5. **回读并启动。** 取得编号后调用 `get_task_info`，核对目标类型、需求、前置任务、产品、处理人、优先级、名称和完整明细。设计任务另回读不评审设置、非空理由、提效方式及执行模板绑定；工具无法回读的项目记录为未核实，不以调用回执代替最终设置。状态为待启动（`0`）时调用 `start_task`，再回读状态；状态为进行中（`1`）或开发中（`4`）时不重复启动。其他状态回报 `TASK_STATE_NOT_STARTABLE`。
6. **处理未知结果。** 创建或启动回执不明确时，先回查完整任务列表及任务详情；不得直接重试不确定的写入。确认没有匹配任务后才可重新尝试创建。

## 回报

以 `READY` 返回来源任务编号及类型、目标类型、目标任务编号、复用或新建结果、来源文档摘要、关键字段回读和活动状态。任何身份、明细或状态未确认时返回 `BLOCKED`，保留已取得的编号与证据。

## 严格匹配拒绝后的继续执行

设计来源关闭被严格匹配或未完成前置任务拒绝时，按已核实的 CONTINUE_WITH_WARNINGS 分支继续工时与 create_task。开发任务统一填写 AIGC-开发辅助【其他工具】，并绑定 Aegis ·【开发】常规需求开发。随后调用 start_task；若前置条件仍阻止启动，回读待启动状态并保留已创建任务，传递新任务编号和启动限制，不重复建单、不伪报启动。其他身份、来源、回填或工时错误不使用此例外。
