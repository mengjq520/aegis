---
name: document-delivery
type: skill
description: >
  完成 Dev Hub 正式流程 REL-03「文档与交付」节点。按当前任务类型，开发任务回填交付信息、完成任务并调用既有 git-commit；
  设计任务在方案已回填后完成当前任务。用于 REL-03 节点或正式 Dev Hub 任务的最终交付收尾。
disable-model-invocation: true
version: 1.0.0
status: candidate
responsibility: 完成 REL-03 阶段交付并核实平台与代码提交结果
targets: [claude]
tier: core
risk: high
triggers:
  - 正式 Dev Hub 流程进入 REL-03 文档与交付节点
  - 用户明确要求执行当前 Dev Hub 任务的最终交付收尾
dependencies:
  skills:
    - design-plan-writeback
    - git-commit
  mcp:
    - dev-hub
inputs:
  - name: task_number
    required: true
    description: 当前 Dev Hub 任务编号
  - name: tproduct_id
    required: false
    description: 可选的当前任务技术产品编号；以 get_task_info 回读值为准
  - name: design_writeback_result
    required: false
    description: 设计任务前序 design-plan-writeback 的结果；设计分支要求 READY
  - name: delivery_evidence
    required: false
    description: 本任务交付证据；按已完成工作自行核算工时，无须调用方提供工时
outputs:
  - name: delivery_result
    format: inline report
    description: 任务类型、字段回读、Dev Hub 完成状态、Git 提交回执及 READY / PARTIAL / BLOCKED
boundaries:
  - 仅处理当前 REL-03 任务，不建立新任务、不修改需求或方案设计内容
  - 所有写入前确认任务编号、任务类型、技术产品编号及当前状态
  - 只向 git-commit 传递本流程中用户已明确授权的提交来源；提交范围、模板、Hook 与禁止自动 push 仍由 git-commit 管理
  - 不推送代码或建立 Pull Request
  - 不向用户询问可由交付证据估算的工时；按本任务已完成工作自行核算，并在工时描述中标明估算依据
  - 平台写入结果未知时先回读，不盲目重试或重复登记工时
failure_codes:
  - code: TASK_NOT_CONFIRMED
    meaning: 任务详情无法读取或编号、产品、类型不匹配
  - code: DELIVERY_EVIDENCE_MISSING
    meaning: 开发交付字段缺少可从本次变更与验证证据整理的内容
  - code: PRODUCT_FIELDS_UNKNOWN
    meaning: 产品配置要求的附加完成字段未能确认
  - code: WORKLOAD_UNCERTAIN
    meaning: 缺少足以确认任务身份、完成范围或已登记工时的数据，无法形成不重复的工作量估算
  - code: WRITE_RESULT_UNKNOWN
    meaning: 平台操作结果未知且回读无法确认
  - code: DESIGN_WRITEBACK_NOT_READY
    meaning: 设计方案回填或附件未达到 READY
  - code: TASK_COMPLETION_FAILED
    meaning: 任务完成调用失败或回读未显示完成
  - code: COMMIT_NOT_CONFIRMED
    meaning: git-commit 未能返回并核实提交结果
gates:
  - task-identity-confirmed
  - read-after-write
tags: [dev-hub, delivery, rel-03]
updated: 2026-11-30
---

# document-delivery — REL-03 文档与交付

## 阶段契约

本 Skill 只拥有 REL-03 收尾。先读取任务详情并选定一个任务类型分支，完成该分支后输出交付状态。

| 任务类型 | 前置条件 | REL-03 结果 |
| --- | --- | --- |
| 开发 | 实际修改与自测完成，交付信息及实际工时可核实 | 回填交付字段并回读 → 完成开发任务并回读 → 调用 `git-commit` 并核实提交 |
| 设计 | `design-plan-writeback` 的 `READY` 结果 | 完成当前设计任务并回读 |

任务类型以 Dev Hub `get_task_info` 当前返回的任务类型为准，不以流程节点名称、运行标题或对话猜测替代。无法识别为开发或设计任务时回报 `TASK_NOT_CONFIRMED`。

## 步骤

1. **核验任务边界。** 调用 `get_task_info(task_number=<task_number>)`。以任务详情回读的技术产品编号为权威值；若调用方提供了 `tproduct_id`，必须核对一致。确认任务编号、产品编号、任务类型、当前状态和当前操作人可执行的操作。缺失或不一致时回报 `TASK_NOT_CONFIRMED`。记录字段现值和状态，后续所有操作限定在这一个任务。
2. **按任务类型分流。**
   - 开发任务：执行步骤 3 至 6。
   - 设计任务：执行步骤 7。
3. **整理开发交付资料。** 从实际变更、执行记录和已确认用户信息形成下列内容：
   - `modified_file`：实际修改的文件清单。
   - `edit_description`：实际修改说明。
   - `suggestion`：测试建议。
   - `integrate_attention`：集成注意事项；无注意事项时写明“无”。
   - `self_test_desc`：已实际完成的自测及结果；未执行的检查不得写成已通过。
   - `efficiency_type_name`：从 Dev Hub 字典中选取与实际开发方式一致的值。
   - `real_workload`：根据已完成工作与交付范围估算；若平台已有工时，扣除与本次范围重叠的已登记部分。

   根据当前运行记录、代码差异／设计文档、自测结果和 Dev Hub 工时记录核算工作量。优先采用可核实的活跃工作时长；没有计时证据时，将已完成工作拆成需求与代码分析、设计或实现、验证、自测、交付回填等活动，按活动范围与复杂度分别估算后求和，按 0.5 小时取整。读取任务估算只作合理性对照，不直接复制；偏离时按交付证据说明。查询当前任务已有工时并扣除与本次完成范围重叠的已登记部分，避免重复记账。将分项、合计和估算／实测依据写入完成接口工作描述，不把推算值称为实测时间。最终传入的单日 `real_workload` 必须大于 0 且不超过 24 小时；总量超过单日上限时，按可追溯的工作日期拆分，先用 `submit_task_workload` 只补登以前日期尚未登记的部分，再由完成接口登记当前日期未登记部分，不得截断、重复登记或塞入单日。只有任务身份、完成范围或既有工时记录本身无法确认时才回报 `WORKLOAD_UNCERTAIN`；不得因缺少用户提供的小时数而阻塞。若产品配置要求附加完成字段（如兼容性说明、修改补充说明、发放说明、开关／菜单配置或表结构变更），先从权威产品配置和实际交付证据取得值；无法确认时回报 `PRODUCT_FIELDS_UNKNOWN`。不得以空值猜测绕过必填配置。
4. **回填开发交付字段。** 使用 `update_task_info(task_nums=<task_number>, append_update=false, ...)` 更新 `modified_file`、`edit_description`、`suggestion`、`integrate_attention`、`self_test_desc`；如产品配置要求其他字段，连同对应字段一并提交。`append_update=false` 对这些文本字段采用覆盖方式。完成后用 `get_task_info` 回读并逐字段核对内容。若调用结果未知，先回读；确认未写入前不得重发，回读仍不确定时回报 `WRITE_RESULT_UNKNOWN`。
5. **完成开发任务。** 仅在步骤 4 回读通过且必填字段齐全后，按步骤 3 的交付证据核算 `real_workload`，将工作分项与依据写入 `description`，再调用 `finish_develop_task`。该接口要求提供 `task_nums`、`tproduct_id`、`real_workload`、`description`、`efficiency_type_name`、`modified_file`、`edit_description`、`suggestion`；同时传入同一冻结交付资料中的 `integrate_attention`、`self_test_desc`，以及适用的产品配置必填项，确保任务完成记录与步骤 4 回填内容一致。此处只调用一次完成接口，不再另行调用工时填报接口。该接口只接受处于“审核不通过”“开发中”或“测试不通过”的开发任务；不符合条件时停止，不改用通用 `finish_task`。随后重新调用 `get_task_info` 核验任务完成状态。结果未知时先回读，不重复完成调用。
6. **提交开发代码。** 仅在 Dev Hub 回读确认开发任务完成后，调用既有 `../git-commit/SKILL.md`，传入当前任务编号、实际变更信息，以及 `authorization_source=用户明确批准的 REL-03 开发任务完成后调用 git-commit 提交代码`。该用户授权已由本交付流程定义，不要求再次确认。由 `git-commit` 按公司规范检查当前分支和变更、精确暂存、使用公司模板并核实提交；版本号只有在本次提交包含需人工确定版本的受控源文件且项目规则无法推导时才构成阻塞，派生型 `deploy.xml` 版本不阻止源代码提交。本 Skill 不自行替代该提交流程，也不推送。提交未确认时任务平台状态可以报告为已完成，但整体交付标记为 `PARTIAL`，并附 `COMMIT_NOT_CONFIRMED`。
7. **完成设计任务。** 确认 `design_writeback_result` 为 `READY`，且任务详情中的“设计方案”字段已回读包含定稿方案。`READY` 必须同时涵盖设计字段回填和 Markdown 附件上传回查。若前置结果缺失或不是 `READY`，回报 `DESIGN_WRITEBACK_NOT_READY`，不重复设计回填，也不完成任务。

   按方案范围、分析深度、涉及模块、设计文档／图表、迭代次数及回填工作，自行估算已完成工作量。优先采用当前运行记录可核实的活跃时长；否则按步骤 3 的活动拆分并以 0.5 小时取整。读取任务估算只作合理性对照；按当前任务查询已登记工时，仅补本次范围内尚未登记的投入。把分项与合计写入 `description`，例如“需求与代码分析 1.0h + 方案与图表 1.5h + 设计回填及附件核验 0.5h = 本次登记 3.0h（按交付活动估算）”。调用前确认本日未登记工作量大于 0 且不超过 24 小时；若估算总量跨日，先按可追溯日期补登记之前日期的差额，再由 `finish_task` 仅记录本日差额。无需用户提供或确认小时数，也不得把推算值称作实测实际时间。只有任务身份、完成范围或既有工时记录无法确认时才回报 `WORKLOAD_UNCERTAIN`，说明缺失证据，不询问用户自行选数。随后调用 `finish_task(task_nums=<task_number>, tproduct_id=<任务详情中的产品编号>, real_workload=<本日未登记工作量>, description=<含分项与估算依据>)` 完成当前任务，不传 `suggestion`，避免覆盖设计方案。完成后调用 `get_task_info` 回读任务状态；结果未知时先回读，不重复调用。
8. **汇总结果。**
   - `READY`：所选分支的所有平台状态均已回读确认；开发任务另有 `git-commit` 成功回执和提交号。
   - `PARTIAL`：有明确成功部分，但提交或其他可分离步骤未确认。
   - `BLOCKED`：任务身份、前置条件、必填资料或平台状态无法确认。

## MCP 操作

| 目的 | 工具 | 核验重点 |
| --- | --- | --- |
| 任务识别与结果回读 | `get_task_info` | 任务类型、编号、产品、状态、交付字段 |
| 回填开发资料 | `update_task_info` | 五个指定字段与产品配置要求字段 |
| 查询既有工时 | `get_personal_workload_list` 或任务详情工时记录 | 按任务和工时日期过滤，识别已登记部分以避免重复 |
| 完成开发任务 | `finish_develop_task` | 开发状态、实际工时、提效方式、产品必填项 |
| 完成设计任务 | `finish_task` | 仅当前非开发／非测试设计任务；不传 `suggestion` |
| 代码提交 | `git-commit` Skill | 提交号、精确文件范围、无推送 |

## 回报

报告当前任务编号和类型、五项开发字段的回读结果、任务完成状态；开发任务再报告提交号及涉及文件。设计任务报告方案回填／附件 READY 证据与任务完成状态。不得把平台调用成功回执、提交命令已执行或本地文件存在单独视为交付完成。
