---

name: dev-design
type: skill
description: >
  编写软件架构设计、概要设计、详细设计，或整理与汇出已有设计成果。
  触发：架构方案、模块与业务流程设计、接口与数据详细设计、设计说明书、设计成果汇总。
  不回填平台。
version: 4.0.0
status: draft
responsibility: 将需求与工程约束转换为可实施、可追溯的软件设计成果
risk: low
triggers:
  - 架构设计
  - 概要设计
  - 详细设计
  - 设计说明书
  - 整理设计成果
inputs:
  - name: requirement
    required: false
    description: 设计时必需；需求、范围与验收条件，或可读取的来源路径
  - name: mode
    required: false
    description: architecture、overview、detailed；整理已有成果时使用 delivery
  - name: context
    required: false
    description: 工程证据、约束、上游设计，以及调用方已核实的任务编号、类型、需求标题与来源
  - name: artifacts
    required: false
    description: 整理时必需；已有成果路径与已知版本
  - name: output_path
    required: false
    description: 无平台任务或跨文档整理时的明确输出路径；不得覆盖已批准成果
  - name: document_template
    required: false
    description: 用户指定模板；未指定使用包内共用模板
outputs:
  - name: design_result
    format: both
    description: 设计文件、验证结论、证据来源、待确认项与成果路径
boundaries:
  - 只产出本地设计，不修改业务代码、启动平台任务、回填或上传
  - 平台事实由外层核实；独立设计不要求平台任务编号
  - 现状须有来源，新增对象标为提案；关键未知项不得猜测
  - 自检不代表独立评审、人工批准或实际测试；不覆盖已批准成果
failure_codes:
  - code: AMBIGUOUS_MODE
    meaning: 无法唯一确定设计模式，或显式模式与明确请求冲突
  - code: MISSING_INPUT
    meaning: 缺少当前模式所需需求或设计成果
  - code: SOURCE_UNAVAILABLE
    meaning: 指定来源不可读取
  - code: BLOCKED_DECISION
    meaning: 关键范围、规则或约束未决，无法形成可实施设计
  - code: INCONSISTENT_DESIGN
    meaning: 设计与需求、工程事实或上游约束存在未解决冲突
  - code: UNSUPPORTED_OPERATION
    meaning: 请求平台回填、上传或外部操作恢复，应由外层流程处理
  - code: OUTPUT_UNAVAILABLE
    meaning: 无法写入成果，或用户要求的格式缺少生成与验证能力
  - code: OUTPUT_CONFLICT
    meaning: 同一任务目录存在多个候选主文档，或已有主文档与本次文件名不一致，必须先核实
gates:
  - none
---

# 软件设计

将需求与工程约束转换为一份可实施、可评审的设计。平台任务读取、需求关联、状态校验、启动、审批与回填由调用方负责，不在本 Skill 重做。

## 选择设计深度

优先采用明确请求，并与调用方已核实的任务类型核对；冲突时返回 `AMBIGUOUS_MODE`，列出冲突来源。没有平台任务时依目标选择；无法唯一确定才询问。不自动串联三个设计阶段。

| 目标 | mode | 按需读取 |
| --- | --- | --- |
| 系统、数据或部署边界及关键技术决策 | architecture | [架构设计](references/architecture.md) |
| 功能模块、业务流程与接口轮廓 | overview | [概要设计](references/overview.md) |
| 可编码的工程对象、接口字段、数据与处理逻辑 | detailed | [详细设计](references/detailed.md) |
| 汇总或修订已有成果，不重新设计 | delivery | [成果整理](references/delivery.md) |

`delivery` 是操作，不是第四种设计任务类型。旧 `designType` 可映射为同名小写模式；旧 `operation=REGISTER_AND_PREPARE` 仅整理本地成果，`EXECUTE/RESUME` 返回 `UNSUPPORTED_OPERATION`。

## 执行与交付

1. 读取需求及相关工程证据；复用有来源的 context，只补资料缺口。设计需要需求，整理需要 artifacts，缺失返回 `MISSING_INPUT`。
2. 使用[共用模板](template/design.md)或用户模板，按当前深度写清本次变化、依据、异常路径与验证方式。只展开受影响内容，不要求填满固定章节。非关键未知项标明假设与影响；关键决策未定返回 `BLOCKED_DECISION`。
3. 需求/AC 对应到方案及可检查的预期。自检来源、需求覆盖、上下游一致性与可实施性；检查结论和未决项写在主文档内。
4. 写出实际主文档。有关联任务时，调用 `scripts/design_output_path.py --project-dir <项目根> --task-no <已核实编号> --design-type <中文类型> --requirement-title <真实需求标题>`，沿用 `docs/design/{任务编号}-{设计类型}/` 和脚本生成的文件名。失败即停止，不另选路径。无任务时使用明确 output_path；未提供则先确认存放位置。重新执行更新同一主文档；已批准版本须先取得修订范围与目标位置。
5. 读回主文档与图表引用，确认非空、无占位符、类型与范围一致。独立图放在主文档旁的 `diagrams/`，使用相对引用；图形按需要生成。默认只交付一份 Markdown，用户明确要求时才生成并验证 DOCX/PDF/ZIP，不另建自检报告或空清单。

正文、图题与用户说明使用「架构设计／概要设计／详细设计／设计说明书」，不暴露 mode 或流程标识。保留真实任务标题，类型前缀不重复；多类型整理使用「设计说明书」并保留来源类型。

返回 `mode`、`result`（`ready_for_review/draft/blocked`）、实际文件链接、`validation_summary`、`open_issues`；阻断附 `failure_code` 和已有草案。只有必需成果齐全、自检通过且无关键冲突时才返回 `ready_for_review`。本地成果生成不代表平台交付完成。
