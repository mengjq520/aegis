---
name: task-completion
type: skill
description: >
  设计方案已回填且符合任务主题后，先完成设计任务，再确认当日工时入账，
  最后创建关联开发任务并回读。
  触发：任务完成、填报工时并完成、task-completion。
version: 1.5.0
status: draft
responsibility: 先完成设计任务，再确认当日工时，最后创建关联开发任务并回读
targets: [claude, cursor]
tier: extension
risk: medium
triggers:
  - task-completion
  - 任务完成
  - 填报工时并完成
  - 完成设计任务
dependencies:
  mcp:
    - dev-hub
  scripts:
    - scripts/submit_workload.py
    - scripts/create_task.py
    - scripts/finish_task.py
inputs:
  - name: task_no
    required: true
    description: 设计任务编号（T…）
  - name: task_id
    required: false
    description: 平台任务 ID；与 task_no 须与 get_task_info 一致
  - name: product_no
    required: true
    description: 产品编号；finish_task 等接口必填 tproduct_id
  - name: work_date
    required: true
    description: 工作日期 yyyy-MM-dd
  - name: actual_hours
    required: true
    description: 设计任务当日实际工时（大于 0 且不超过 24，非开发任务预估工时）
  - name: delivery_result
    required: false
    description: 串接时提供当前任务 DELIVERED 及回读证据；独立调用仍须读取平台核验方案
  - name: follow_up
    required: true
    description: none（说明不建开发任务的理由）或 development（完整 developer_tasks）；不支持隐式建立后续设计任务
  - name: operation_record
    required: false
    description: 恢复时必须提供原完成、工时与子任务操作证据，避免重复提交
  - name: completion_progress
    required: false
    description: 完成百分比，默认 100
  - name: work_description
    required: true
    description: 当日工作实际说明
outputs:
  - name: completion_result
    format: both
    description: 结构化父任务、工时、必需子任务状态及证据、恢复位置与人类可读摘要
boundaries:
  - 工时登记只运行 `scripts/submit_workload.py`；禁止 Agent 直调 `submit_task_workload`
  - 创建任务只运行 `scripts/create_task.py`；禁止 Agent 直调 `create_task`
  - "`finish_task` 只运行 `scripts/finish_task.py`；设计方案未回填或与任务主题不一致时不得调用"
  - 不负责重新设计、回填设计方案、生成 Word、擅自上传附件
  - actual_hours 为设计实际工时，developer_tasks[].estimated_hours 为开发预估工时，禁止混淆
  - 开发任务完成走 finish_develop_task，不在本 Skill 默认路径
failure_codes:
  - code: BLOCKED
    meaning: 前置条件或必填项缺失
  - code: MCP_UNAVAILABLE
    meaning: dev-hub 不可用或鉴权失败
  - code: WORKLOAD_REJECTED
    meaning: submit_task_workload 返回失败
  - code: FINISH_REJECTED
    meaning: finish_task 被平台拒绝（含严格匹配不支持接口完成）
  - code: WORKLOG_UNVERIFIED
    meaning: 工时是否入账未知，停止补记及后续写入
  - code: PARTIAL
    meaning: 部分写入成功，回读未完全一致
gates:
  - user-confirm
tags: [dev-hub, task, workload]
updated: 2026-11-08
---

# task-completion｜任务完成

只处理设计任务的完成、当日工时确认，以及明确要求的关联开发任务。平台参数参阅 [references/mcp-workload.md](references/mcp-workload.md)，恢复顺序参阅 [references/platform-completion-adapter-contract.md](references/platform-completion-adapter-contract.md)。

## 进入与预检

1. 串接调用必须收到当前任务 `delivery_result.status=DELIVERED`，核对任务编号、需求、设计类型和回读证据。独立调用不强求交付报告，但仍须读取真实平台数据核验设计方案。
2. 读取任务类型及 `design_description`：只接受架构、概要或详细设计；方案非空且与当前任务主题一致。完成前运行 `finish_task.py --dry-run` 核验脚本实际闸门；不修改方案以凑合脚本匹配。不以审批状态或成果哈希作为本节点额外的完成闸门，交付验收归前置节点。
3. 有可靠的平台严格匹配配置时读取并保留来源，不另编一个不存在的配置查询工具，也不将未查到开关一概当成接口必定拒绝。已知开启且当前完成接口不支持时停止；无法提前确认时，以合法预检与完成接口的真实结果为准，遇到 strict_match 按下方规则结束，不建立子任务绕过限制。
4. `actual_hours` 必须大于 0 且不超过 24，来自已确认实际工时，不能用 AI 执行时间估算。`work_date` 按已确认的业务时区核对当天；当前 finish_task.py 不接受历史工作日期参数，不能用它登记过去日期。有时区或日期歧义先澄清。
5. 预先收齐并展示后续任务策略。`follow_up=none` 记录无须建立开发任务的明确理由；`follow_up=development` 必须提供全部必填配置。架构、概要设计不自动推定要建立开发任务。建立后续概要／详细设计任务属于外层 Workflow，本 Skill 不支持。
6. 在完成父任务前查询既有关联开发任务、核对版本和关联，准备创建或复用计划。不得父任务完成后才发现必填项缺失。
7. 恢复执行先检查原操作记录并回读平台。父任务已完成时不得重新调用完成接口。完成或工时操作结果未知时先核对，不重试写入。既无记录又发现任务已完成则停止，不能猜测本次工时是否已登记。

平台提示若仍要求先记工时再完成，或要求本节点重复人工审批，列明它与当前 Skill 的顺序／闸门冲突，不混合执行。check 阶段只回读，不重新完成、补记或建单。

## 预览与授权

完成父任务、补工时、建立开发任务分别使用包内脚本。已有授权涵盖明确目标和参数时不重复要求确认；否则先展示具体参数与影响，由外层取得确认。`--yes` 是实际写入，不得用于试探。

保持 cwd 为业务项目根，先确定当前实际加载的 skill_dir 与 project_dir。所有包内脚本用完整路径执行，避免 `.claude` 符号连结让根目录或 MCP 配置选错。CLI 已登入不等于脚本具备 MCP 凭证；缺少配置／凭证时保留原错误，不改认证或输出密钥。

完成预览命令：

```bash
python3 "$skill_dir/scripts/finish_task.py" \
  --project-dir "$project_dir" \
  --task-no "$task_no" --hours "$actual_hours" \
  --description "$work_description" --dry-run
```

预览通过并获授权后使用相同参数，将 `--dry-run` 换成 `--yes`。只通过脚本执行，不直接调用 MCP 的完成、工时或创建工具。不传 `suggestion`，保留已回填方案与附件。

## 固定提交与恢复顺序

### 1. 完成设计任务

`finish_task.py` 在同一任务上只提交一次，`real_workload` 随完成请求提交。保存 stdout、实际提交参数和平台响应，再回读任务状态。

- 平台拒绝：停止全部后续写入，不补工时、不建立开发任务。
- `reason: strict_match`：结束为 `FINISH_REJECTED`，本会话该任务不再重试；用户明确确认配置已变更后重新预检。界面已完成仅允许恢复核验，不再调用完成接口。
- 超时、断线或状态未知：记录不确定状态，仅回读核验；不得再次提交以确认结果。
- 已有成功记录且平台已完成：复用证据，进入工时确认。

### 2. 确认工时

`finish_task` 的请求含工时，或回传 `code=200`，只证明提交或业务响应，不单独证明工时记录已入账。必须取得能匹配任务、工作日期、小时数及本次操作的真实工时记录或可靠的入账凭证。

| 工时证据 | 动作 |
| --- | --- |
| 明确已入账且与本次一致 | 复用证据，不调用补记 |
| 明确未入账，且可靠查询已排除处理中或延迟 | 才能预览补记同一笔工时 |
| 详情无工时行、查询无能力、响应未知或无法排除延迟 | `WORKLOG_UNVERIFIED`，停止补记及后续写入 |
| 已有工时但不能确认是否包含本次 | 保持未知，停止，不能按差额猜测 |

`get_task_info` 通常没有工时明细。`not_in_task_info` 只能表示查询未提供证据，不能当作零工时、未入账或可安全补记。

只有确认未入账时才执行：

```bash
python3 "$skill_dir/scripts/submit_workload.py" \
  --project-dir "$project_dir" \
  --task-no "$task_no" --work-date "$work_date" \
  --hours "$actual_hours" --progress 100 \
  --description "$work_description" --dry-run
```

核对并获授权后换为 `--yes`。同日累计提示不得自动加 `--allow-same-day-sum`；须展示已有记录与补记依据，并取得明确授权。补记成功后仍核对入账证据。超时先查询，不再次提交。

### 3. 建立或复用关联开发任务

只在父任务完成与工时确认后执行。`follow_up=none` 记录有理由的 skipped，子任务不属于本次成功条件；`development` 按确认的配置执行。

创建使用 `$skill_dir/scripts/create_task.py` 并传 `--project-dir "$project_dir"`；参数沿用该脚本 `--help`，真实字段来源及约束见 [references/developer-task.md](references/developer-task.md)。先 `--dry-run`，核对后 `--yes`。Agent 不直接调用 `create_task`。

创建前再次查询既有任务，优先使用平台幂等能力；没有则比较父设计任务、需求、规范化名称和修改版本。有唯一匹配时复用；有歧义则停止。创建结果未知先查证，不重建。创建后回读关联、处理人、预估工时、版本等必填值。不自动启动开发任务，不删除部分成功任务。

## 最终结果

返回 `completion_result`，包括 `task_no`、`status`、`failure_code`（适用时）、父任务完成状态及证据、工时 `credited/absent/unknown` 及证据、后续策略、已创建或复用的任务编号、保留方案与附件核对结果、待处理事项和恢复位置。

- `SUCCESS`：父任务完成、工时已确认，所有本次必需开发任务均回读通过，方案与附件保留。
- `PARTIAL`：已经有成功的外部操作，其余步骤失败或无法确认；`failure_code` 指明原因。
- `BLOCKED`：前置条件或必填资讯缺失且未发生写入。
- `FAILED`：平台操作明确失败且未产生已确认的部分成功。

`FINISH_REJECTED`、`WORKLOG_UNVERIFIED` 为失败码，不是额外的成功状态。只有 `SUCCESS` 才表示本节点完成。外层、逐步骤与内层结果任一有阻塞或失败，都不得被成功摘要掩盖；“确认 BLOCKED 描述属实”不是检查通过。恢复从未完成步骤继续，不重跑已完成父任务，不重记工时，也不重复建立子任务。

若调用方提供 runCode/nodeId，原样保留，用它与真实任务编号共同核对本次操作记录。展开节点 ~1／@2 不能直接拿旧节点成功结果抵销当前未完成项。
