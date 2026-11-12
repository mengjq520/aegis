---
name: task-completion
type: skill
description: >
  设计方案已回填且符合任务主题后，先完成设计任务，再确认当日工时入账，
  最后创建关联开发任务并回读。
  触发：任务完成、填报工时并完成、task-completion。
version: 1.4.0
status: stable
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
    description: 设计任务当日实际工时（0–24，非开发任务预估工时）
  - name: completion_progress
    required: false
    description: 完成百分比，默认 100
  - name: work_description
    required: true
    description: 当日工作实际说明
outputs:
  - name: completion_result
    format: markdown
    description: 工时登记、子任务创建、父任务完成与回读摘要
boundaries:
  - 工时登记只运行 `scripts/submit_workload.py`；禁止 Agent 直调 `submit_task_workload`
  - 创建任务只运行 `scripts/create_task.py`；禁止 Agent 直调 `create_task`
  - `finish_task` 只运行 `scripts/finish_task.py`；设计方案未回填或与任务主题不一致时不得调用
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
  - code: PARTIAL
    meaning: 部分写入成功，回读未完全一致
gates:
  - user-confirm
tags: [dev-hub, task, workload]
updated: 2026-11-08
---

# task-completion｜任务完成

效能 MCP 工具说明见 [references/mcp-workload.md](references/mcp-workload.md)；平台完成顺序见 [references/platform-completion-adapter-contract.md](references/platform-completion-adapter-contract.md)。

## 1. 职责边界

负责：

1. 核验设计方案已回填，且与当前任务主题一致。
2. 读取产品「设计-开发严格匹配模式」。
3. **经 `scripts/finish_task.py` 完成设计任务。**
4. 回读确认当日工时已入账；完成接口未写入时，才经 `scripts/submit_workload.py` 补记。
5. 工时确认后，创建一个或多个关联开发任务。
6. 保留已回填的设计方案字段和已有附件。
7. 回读验证父任务、工时和开发任务。

不负责重新设计、人工审核、回填设计方案、生成 Word、擅自上传附件、创建无关任务或执行开发部署。

## 2. 完成闸门

按顺序检查：

1. 任务类型是「详细设计」「概要设计」「架构设计」之一，类型码分别是 `103`、`102`、`106`。其他类型不改完成状态。
2. `design_description` 已有正文，设计方案已经回填。
3. 正文与当前任务标题是同一主题。去掉「架构设计 / 概要设计 / 详细设计」等类型词后，标题主体必须出现在设计方案里。

三件都成立，才允许 `scripts/finish_task.py` 把任务状态改为完成。类型不符、缺方案或主题对不上，返回 `BLOCKED`，不得调用完成接口。

不再用评审 `APPROVED`、成果哈希或人工检查 `PASS` 作为本节点闸门。

`finish_task` 对同一任务只调用一次。返回 `reason: strict_match` 时，本节点立刻结束，结果是 `FINISH_REJECTED`。

这条结果表示项目或产品开了设计开发严格匹配，接口不接收开发人员和预估工时，也不能改完成状态。禁止换参数再调，禁止补 `suggestion`，禁止为此再建开发任务。同一任务号在这次会话里再被要求完成时，只复述上一次平台原文，不再发起完成调用。用户明确说明开关已关闭，或界面上该任务已经是已完成，才允许重新调用。

## 3. 完成接口

脚本对应图中字段：

| 图中参数 | 脚本 | 说明 |
| --- | --- | --- |
| `tproduct_id` | 任务上的 `product_no`，或 `--product-no` | 必填 |
| `task_nums` | `--task-no` | 必填 |
| `real_workload` | `--hours` | 必填，数字，当日工时，大于 0 且不超过 24 |
| `description` | `--description` | 可选，随工时写入工时表 |
| `suggestion` | 不传 | 设计方案已在任务上，禁止用本字段改写 |

本接口在完成之前调用，必填的 `real_workload` 会随完成写入工时表，这一笔就是当日工时。完成后只回读，不要再用 `submit_workload.py` 对同一天另记一笔。完成被拒绝时通常不会入账，这时才补跑工时脚本。

```bash
python3 skills/task-completion/scripts/finish_task.py \
  --task-no "T…" \
  --hours "4" \
  --description "…" \
  --dry-run
```

用户确认后把 `--dry-run` 换成 `--yes`。exit `0` 且 `ok: true` 后，用 `get_task_info` 回读状态。exit `5` 是平台拒绝。

## 4. 填报人工工时（submit_workload.py）

**硬规则：** 本脚本只做补记。完成接口已经收下的 `real_workload` 不再提交。禁止 Agent 拼装 MCP 调用 `submit_task_workload`。

### Step W1：收集字段

从对话或 `examples/task-completion-input.example.json` 对齐。缺 `actual_hours` / `work_date` / `task_no` 时询问用户，禁止占位符。

### Step W2：预览（--dry-run）

在仓库根（含 `.mcp.json`）运行本 Skill 目录下的脚本（路径以 `.claude/skills/task-completion/` 或 `skills/task-completion/` 为准）：

```bash
python3 skills/task-completion/scripts/submit_workload.py \
  --task-no "T…" \
  --work-date "yyyy-MM-dd" \
  --hours "4" \
  --progress "100" \
  --description "…" \
  --dry-run
```

- exit `0`：原样展示 stdout JSON，向用户确认。
- exit `2`：参数错误，展示 stderr。

### Step W3：提交（--yes）

用户确认后，相同参数加 `--yes`（去掉 `--dry-run`）。真正写入发生在这一步，W2 只是预览。

```bash
python3 skills/task-completion/scripts/submit_workload.py \
  --task-no "T…" \
  --work-date "yyyy-MM-dd" \
  --hours "4" \
  --progress "100" \
  --description "…" \
  --yes
```

- exit `0` 且 stdout 中 `ok: true`：进入后续回读。`same_day_preflight` 为 `not_in_task_info` 时，任务详情不含工时行，不能据此认定当日无工时。
- exit `2`：参数错误，或任务详情里已有同日工时。后者须告知用户平台会累加，用户确认后再加 `--allow-same-day-sum`。
- exit `3`：凭证缺失。
- exit `4`：MCP 不可用，或 `get_task_info` 失败。
- exit `5`：`WORKLOAD_REJECTED`，不得提交父任务完成。

`--description` 必填。`--progress` 只接受 `100`。字段映射见 [references/mcp-workload.md](references/mcp-workload.md)。

### Step W4：回读

用脚本 stdout 的 `platform` 作为工时写入证据。`get_task_info` 通常不含工时明细；`same_day_preflight: not_in_task_info` 不得当成「工时已核对」。父任务状态仍用 MCP `get_task_info` 回读。

## 5. 开发任务配置

每条开发任务用 `scripts/create_task.py` 创建。平台字段对应：

| 输入 | 脚本参数 | 平台字段 |
| --- | --- | --- |
| 任务名称 | `--task-name` | `task_name` |
| 产品编号 | `--product-no` | `product_no` |
| 项目编号 | `--project-no` | `project_no`，必填；从父任务 `get_task_list` 的 `project_no` 读取 |
| 优先级 | `--priority` | `priority_name`，只能是 `紧急/高/中/低` |
| 类型 | `--task-type 2` | `task_type`，开发是数字 `2` |
| 处理人 | `--assignee` | `assignee_id`（域账号） |
| 前置设计任务 | `--pre-task` | `pre_task_number` |
| 需求编号 | `--story-num` | `story_num`；来源为需求时必填 |
| 预估工时 | `--estimate-hours` | `estimate_workload`（数字，不是设计实际工时） |
| 修改版本 | `--version-no` | `version_no` |
| 要求完成时间 | `--estimate-finish` | `estimate_finish_time`，`yyyy-MM-dd HH:mm:ss` |
| 需要审核 | `--review --reviewer` | `review_mark=1`，`reviewer_id` |

先 `--dry-run` 给用户看，确认后再 `--yes`。缺处理人、优先级、产品编号或任务名则 `BLOCKED`，不得猜。

严格匹配模式必须从平台读取真实配置。开关开启时至少一条完整开发任务配置；必填缺失则 `BLOCKED`。

创建前查询当前设计任务下已有的关联开发任务。优先使用平台幂等键；没有时用 `parent_task_id + requirement_id + normalized_task_name + modify_version`。

平台不支持幂等键时：

1. 先查询已有子任务。
2. 比对需求、名称、版本和父任务关联。
3. 已存在且匹配则复用任务 ID，不重复创建。
4. 有歧义时 `BLOCKED`，要求人工确认。

## 6. 提交顺序

固定三步，前一步没确认成功就不做下一步：

1. **完成设计任务。** 类型和方案都通过后，只跑一次 `finish_task.py`（§3）。`--hours` 是当日实际工时。返回 `reason: strict_match` 时三步全部停止，按 §2 结束。不补记工时，不创建开发任务。
2. **确认工时。** 回读第 1 步带上的 `real_workload` 是否已入账。已入账就到第 3 步，不再调用 `submit_workload.py`。完成成功但回读没有这笔工时时，才按 §4 补记同一笔，禁止另记一笔。
3. **创建开发任务。** 工时确认后，按 §5 用 `create_task.py --dry-run` 再 `--yes` 创建或复用。禁止 Agent 直调 `create_task`。创建后回读子任务。

## 7. 设计方案和附件

设计方案字段已由前置节点回填，本 Skill 只核验。完成任务若须携带设计方案，使用已核验原值。保留已有附件；不生成 Word。

## 8. 失败恢复

- 设计方案未回填或主题不符：三步都不做。
- `reason: strict_match`：立即结束。不重试，不补记工时，不创建开发任务。
- 完成已成功但工时未入账，且补记失败：不创建开发任务。
- 开发任务创建失败：父任务完成和已入账工时保留，结果为 `PARTIAL`。
- 不自动删除已创建的开发任务。

## 9. 最终状态

- `SUCCESS`：父任务、工时和必需开发任务全部回读验证通过。
- `PARTIAL`：部分操作成功，最终状态未完全确认。
- `BLOCKED`：前置条件或必填信息缺失。
- `FAILED`：平台操作失败或数据不一致。

只有 `SUCCESS` 才能认定本节点完成。

## 10. 禁止事项

不得虚构工时、人员、版本、任务编号或平台状态；不得重复创建开发任务；不得提前完成父任务；不得修改已批准的设计方案；不得仅凭接口返回成功认定完成。
