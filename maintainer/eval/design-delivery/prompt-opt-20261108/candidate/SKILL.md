---
name: design-delivery
type: skill
description: 交付已经验收的软件设计成果，依单任务或需求汇总范围整理平台实施要点、回填并回读；明确要求正式文档时生成和上传 Word。不重新设计或完成设计任务。
version: 1.1.0
status: draft
responsibility: 将已验收的软件设计成果交付到效能平台并验证交付结果
risk: medium
triggers:
  - 设计交付
  - 回填设计成果
  - design-delivery
inputs:
  - name: handoffs
    required: true
    description: 一个或多个设计成果交接资料，包含任务、需求、设计类型、实际路径、自检及验收证据
  - name: scope
    required: false
    description: task（默认，一笔设计任务）或 requirement（明确要求的需求汇总）
  - name: delivery_profile
    required: false
    description: platform（默认，平台方案回填）或 formal（明确要求 Word 与附件上传）
  - name: platform_mapping
    required: true
    description: 已核实的任务编号、目标字段、写入与回读能力及来源
  - name: document_template
    required: false
    description: formal 使用的正式模板；无模板时仅生成待确认初稿
outputs:
  - name: delivery_result
    format: both
    description: status、scope、逐任务回填及回读证据、适用附件证据、成果指纹与恢复位置
boundaries:
  - 不重新设计、不完成设计任务、不登记工时、不创建或启动后续任务
  - 平台回填遵循 rules/common/api.md，经 dev-workitem 的 backfill 模式执行
  - 自检不等于正式验收；未取得验收证据不得执行平台交付
  - 缺少实际接口、字段映射、授权或回填适配能力时停止，不自行改用其他写入工具
failure_codes:
  - code: BLOCKED_INPUT
    meaning: 范围、来源、版本关系或验收证据缺失或冲突
  - code: BLOCKED_ADAPTER
    meaning: 规定的回填适配器、字段能力或授权不可用
  - code: OUTPUT_UNAVAILABLE
    meaning: 正式文档无法生成或验证
  - code: PLATFORM_FAILED
    meaning: 平台写入或回读失败
  - code: CONCURRENT_CHANGE
    meaning: 平台或本地来源在交付期间改变
  - code: PARTIAL
    meaning: 部分交付已成功，其余步骤未完成

gates:
  - user-confirm
---

# 设计成果交付

独立接受已验收的真实设计成果；由外层 Workflow 安排与其他 Skill 的先后关系。`dev-design` 的本地整理模式不是本节点的必经步骤。

当前节点只交付，不完成任务、不登记工时、不建立或启动后续任务。平台附加提示要求这些操作时，指出与本 Skill 的职责冲突，不将旧流程混入本次执行。check 阶段只核验既有结果，不重跑回填或上传。

## 范围与进入条件

- `scope=task` 为默认：恰好一笔设计任务及其对应类型成果。只回填这笔任务，不要求架构、概要、详细三类齐全。
- `scope=requirement` 仅在明确要求需求汇总时使用：列明本次纳入的任务与设计类型，不自行扩充到未要求的类型。每笔任务仍独立映射和验证。
- `delivery_profile=platform` 为默认：回填平台设计方案并回读，不生成 Word、不上传附件。
- `delivery_profile=formal` 仅在本次明确要求正式 Word 与附件上传时使用，或已确认的本次交付契约明确要求。必须验证 Word 和附件。
- 验收证据须对应当前成果路径、修订或实际内容指纹；允许项目明确配置的正式验收方式。前序设计节点真实的人工 check 结论及其当前成果关联可作为证据，不因证据不叫 APPROVED 就重建一套审批，也不以需求级审核冒充设计成果验收。`ready_for_review`、文件存在与任务已启动均不是验收证据。
- 没有正式模板可以生成标记待确认的本地初稿，但不能据此完成 formal 交付。

## 输入核对与成果指纹

每份 handoff 取得 `task_no`、`requirement_id`、`product_no`、`task_title`、`requirement_title`、`design_type`、`artifact_path`、`diagram_paths`、`design_revision`、`self_check`、`acceptance`。缺少关键值则列出缺项，不从文件名猜测。

读取真实文件，验证需求归属、任务类型、自检与验收证据；自检必须可核验，关键未决事项必须已解决；计算 SHA-256 并记录覆盖文件。没有正式设计版本时，以实际内容指纹追踪，不冒充平台版本。来源文档内的验证章节可作为自检资料，不要求上游另产 metadata 或品质报告。

需求汇总只检查本次纳入成果的版本关系与跨成果一致性。冲突退回来源任务，不擅自修改已验收设计。平台映射必须逐笔包含目标任务及字段，不能把一个需求下三笔任务当成同一笔任务的三个字段。

## 平台方案内容

完整设计保留于原始主文档。每笔待回填文本独立保存，全文即实际提交字符串：

1. 第一行为 `# <设计类型>：<任务主题>`。使用当前任务主题，保留足以让完成节点核对任务标题的文字；需求简称不能替代任务主题。
2. `## 设计重点`：研发必须遵守的规则、边界和要变更的对象。
3. `## 修改步骤`：有顺序的实施步骤，写明对象、动作和可检查的完成条件。
4. 有验收点时增加 `## 开发对照`，对象与验收点均须有设计来源。

只抽取当前任务类型范围内的实施要点。不贴整篇设计、背景、方案比选、评审过程、版本历史、质量报告或运行元资料。保留 Markdown 空行、项目符号和必要的带语言代码块；不混入 HTML、占位符或压成单行的正文。

## 执行

1. 在 Workflow 指定的当前交付目录记录范围、交付策略、来源指纹和逐任务操作状态。独立调用时先确定唯一目录；恢复复用原目录，不另开一批。
2. 验证输入与验收，读取平台当前原值、记录版本及附件列表（只在 formal 适用）。保存实际来源和并发检查证据。
3. 生成逐任务平台 Markdown 并重新读取，核对主题与设计类型。formal 另从完整成果生成真实 DOCX，使用适用的文档工具并验证结构、内容及渲染。未渲染不得声称视觉检查通过。
4. 加载 `skills/dev-workitem/SKILL.md` 的 backfill 模式，经该模式执行已授权的覆盖回填。交付内容、目标字段与 `append_update=false` 必须可表达；若适配器只能写其他字段或强制追加，返回 `BLOCKED_ADAPTER`。禁止另行直调 `update_task_info` 绕过规则。适配器缺失时也不得绕过。
5. 回读每笔任务对应的设计方案，核对归属、主题、完整 Markdown、未截断及内容一致性。平台有格式正规化时记录规则及对比依据，不能直接忽略差异。
6. formal 才使用已授权的真实上传能力，将通过验证的 DOCX 上传到明确指定的需求或任务记录；核对附件 ID、文件名、大小、类型与可访问性。先取得真实工具 schema／平台说明并确认参数与允许格式。`file or files is required` 只能证明本次上传请求缺少有效文件，不能据此推断只支持图片或不支持 DOCX。工作流归档不等于任务附件上传。
7. 输出交付结果。交付记录中的 `DELIVERED` 仅表示本节点完成，不修改设计任务完成状态。

回填与附件上传须在本次授权范围内。已有具体授权不重复询问；缺少授权时展示待写入目标和内容，交由外层 Workflow 取得确认。

## 恢复

每个外部操作记录任务、类型、来源指纹、目标、请求指纹、调用结果与回读证据，不保存认证材料。成功步骤不得重复执行。

- 写入或上传超时、结果未知：先查询真实目标；未知期间不再次写入或上传。
- 字段成功、附件失败：保留字段证据，仅恢复附件步骤。
- 回读失败：仅恢复回读，不重跑写入。
- 平台出现并发修改或来源指纹改变：停止覆盖，重新核对范围与验收。
- 不因交付失败重跑设计，也不完成父任务。

## 返回与完成条件

返回 `delivery_result`：

- `status`：`DELIVERED`、`PARTIAL`、`BLOCKED` 或 `FAILED`；有失败时附 `failure_code`。
- `scope`、`delivery_profile`、实际交付目录。
- `tasks[]`：每笔任务的任务／需求／产品编号、设计类型、来源路径和实际 SHA-256、验收证据、目标映射、回填状态、回读状态、实际回读证据路径。
- formal 的 Word 路径、验证结论、附件 ID、归属及回读结果；platform 将这些标为不适用并给出策略理由。
- `open_issues`、`blockers`、已成功操作与待恢复步骤；若调用方提供 runCode/nodeId，原样保留本次身份。

只有本次范围内全部必需操作及回读通过，才能返回 `DELIVERED`。任何任务 `PARTIAL/BLOCKED/FAILED` 都不能进入该任务的完成节点。返回资料不包含密码、令牌或认证头。

检查器“完成检查”与业务“完成交付”分开：发现必需 Word、回填、附件或回读未完成，即使报告如实记录也只能是 PARTIAL/BLOCKED。不能返回“SUCCESS，含阻塞”。外层与逐任务结果都必须保留阻塞；内层成功不能覆盖外层失败。
