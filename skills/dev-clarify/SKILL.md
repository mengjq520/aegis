---
name: dev-clarify
type: skill
description: 澄清 Dev 平台任务/需求：取得目标、范围与验收标准，并可形成可执行计划。触发：查询任务详情、澄清任务、生成工作计划、dev-clarify。效能需求编号、待启动/设计/开发任务走 decompose-story；待办列表走 dev-inbox。
version: 2.2.0
status: stable
responsibility: 解决 Dev 平台工作项的查询、理解澄清与可执行分解问题
targets: [claude]
tier: core
risk: low
triggers:
  - 查询任务详情
  - 查询需求详情
  - 生成工作计划
  - 澄清任务
  - 工作项澄清
  - dev-clarify
dependencies:
  mcp:
    - dev-hub
inputs:
  - name: task_id
    required: false
    description: 任务单或需求单编号；未提供时必须传 task_detail
  - name: task_detail
    required: false
    description: 已取得的规范化任务事实；提供后不得重复查询 MCP
  - name: mode
    required: false
    description: detail 仅返回规范化详情；plan 返回详情和可执行计划，默认 plan
  - name: output_path
    required: false
    description: 可选计划文件路径；缺省只返回结果
outputs:
  - name: task_analysis
    format: both
    description: 规范化任务详情，以及 plan 模式下的范围、步骤、依赖、风险和验证建议
boundaries:
  - 负责获取事实、理解需求和形成计划，不修改业务代码、不回填 Dev 平台
  - 12 位纯数字或 `#`+12 位数字的效能需求编号必须转交 decompose-story，不在本 Skill 内处理
  - T 编号若要 start_task、模式 A/B、建单或状态流转，转交 decompose-story；本 Skill 只做详情规范化与计划分解
  - 待办列表转交 dev-inbox / `/do-today`
  - 已提供 task_detail 时只分析现有事实，不再次调用 MCP
  - 不负责仓库实现、风险授权、计划确认和运行状态编排
  - 信息不足时列出缺口，不用推测补齐业务事实
failure_codes:
  - code: MISSING_INPUT
    meaning: task_id 与 task_detail 均未提供
  - code: MCP_UNAVAILABLE
    meaning: 需要查询但 dev-hub MCP 不可用或鉴权失败
  - code: TASK_NOT_FOUND
    meaning: 编号不存在或当前用户无权访问
  - code: DETAIL_INCOMPLETE
    meaning: 目标、范围或验收标准不足以形成可执行计划
  - code: OUTPUT_FAILED
    meaning: 用户要求写文件但目标路径不可写
gates:
  - none
tags: [dev-hub, analysis, planning]
updated: 2026-08-16
---

# Dev 工作项澄清

本 Skill 解决从 Dev 平台编号或现有任务事实出发，取得可信上下文并形成可执行计划的问题。
查询、规范化、澄清和分解是同一问题的连续环节，不拆成多个 Skill。

## 执行模式

- `detail`：查询或规范化详情，供需求核对、设计输入、路由等流程使用。
- `plan`：在详情基础上继续分解为可执行步骤；默认模式。

## 执行

1. 校验 `task_id` 与 `task_detail` 至少有一个；两者都有时以 `task_detail` 为事实来源，避免重复查询。
2. 需要查询时，根据用户明确类型或编号选择 DevHub 工具：
   - 任务单：`get_task_info(task_number=<task_id>)`。
   - 需求单：`get_story_info(story_num=<task_id>)`，并调用
     `get_case_info_by_story_num` 补充关联用例。
   - 类型无法确定时询问用户，不猜测。
3. 规范化 `id`、`type`、`title`、`description`、`status`、`priority`、`owner`、
   `acceptance_criteria`、`dependencies`、`related_ids`、`cases` 和 `source`；缺失值标记
   `unknown`。
4. `detail` 模式直接返回规范化事实，不创建计划。
5. `plan` 模式提取当前行为、期望变化、范围、非目标、约束、依赖、验收条件和风险；验收条件编号为 `AC-1`…`AC-n`。拆成 3–8 个可独立执行且可验证的
   子任务。每项写明前置依赖、覆盖的 AC、完成定义和验证建议，粒度约 0.5–3 天。
   验收条件必须可观察（旁人能判对错），禁止只写正确/正常/完善/待定；Write Hook 会拦截笼统 AC。
   无独立验收条款时在计划中写明跳过原因，不得留空 AC 表。
6. 按 [task-plan-template.md](template/task-plan-template.md) 返回结果；只有显式提供
   `output_path` 时才写文件。

## 独立调用

用户可以直接提供 DevHub 编号，也可以粘贴已有详情。Workflow 可按场景选择 `detail` 或 `plan`，
但不得为同一编号重复查询。
