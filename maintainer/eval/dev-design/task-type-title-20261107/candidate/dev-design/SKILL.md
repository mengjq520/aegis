---
name: dev-design
type: skill
description: >
  编写软件架构设计、概要设计、详细设计，或整理与汇出已有设计成果。
  触发：架构方案、模块与业务流程设计、接口与数据详细设计、设计说明书、设计成果汇总。
  只给效能编号时先由工作项能力取得事实；本 Skill 不查询任务状态或回填平台。
version: 3.1.2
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
  - name: mode
    required: false
    description: architecture、overview、detailed 或 delivery；缺省按明确意图路由
  - name: requirement
    required: false
    description: 需求背景、描述、范围与验收标准；设计模式必需，可提供可读取文件
  - name: context
    required: false
    description: 已取得的现状证据、技术约束、上游设计或规范化任务事实（含有来源的任务类型与标题），不重复查询
  - name: artifacts
    required: false
    description: delivery 必需，待整理成果的路径、版本及已知审查结论
  - name: output_path
    required: false
    description: 指定成果路径；缺省使用工作区 workflow_artifacts/design/<mode>/，重名时另建版本
  - name: operation
    required: false
    description: 仅用于识别旧 delivery 调用；REGISTER_AND_PREPARE 只整理本地成果，EXECUTE/RESUME 不在本 Skill 执行
  - name: document_template
    required: false
    description: 用户指定的设计文件模板；未提供时使用包内模板
outputs:
  - name: design_result
    format: both
    description: 设计文件、验证结论、证据来源、待确认项与成果路径
boundaries:
  - 一次调用只进入一种模式，不自动继续其他设计阶段或平台交付
  - 只生成本地设计成果，不修改业务代码、不执行数据库变更、不启动或回填任务
  - 既有事实须有来源；拟新增内容明确标记为提案，关键未知项不能靠推测补齐
  - 设计自检不代表独立审查或人工批准；保留原成果，不覆盖已批准版本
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
    meaning: 无法写入成果，或缺少所需格式的生成与验证能力
gates:
  - none
---

# 软件设计

先确定设计意图，再读取该模式材料。平台编号不是设计模式，也不是生成事实的依据。

## 模式路由

| 用户意图 | 模式 | 首次只读文件 | 完成条件 |
| --- | --- | --- | --- |
| 系统边界、技术选型、数据流、部署与容量架构 | `architecture` | [architecture.md](references/architecture.md) | 形成有依据的边界、方案决策及风险 |
| 功能拆分、模块、业务流程、领域与接口概要 | `overview` | [overview.md](references/overview.md) | 需求可追溯到模块、流程与接口 |
| 工程变更、接口字段、数据结构、事务与实现逻辑 | `detailed` | [detailed.md](references/detailed.md) | 说明实现位置、处理逻辑及验证方式 |
| 设计成果整理与汇出：汇总已有设计、统一术语、编排说明书 | `delivery` | [delivery.md](references/delivery.md) | 返回本地文件与一致性检查结果 |

路由规则：

1. 合法显式 `mode`、用户明确请求和 `context` 中有来源的设计任务类型必须一致；任务类型按下表映射。任意冲突返回 `AMBIGUOUS_MODE`，列明来源与冲突，不静默覆盖。没有任务类型且无显式模式时，才按明确设计意图推定。
2. 模式非法、意图不明或显式模式与明确请求冲突时，返回 `AMBIGUOUS_MODE` 并询问；不凭需求正文中的关键词切换模式。
3. 同时要求多种模式时，只执行有明确先后顺序的第一项；没有顺序则询问，不自行串联整个生命周期。
4. 只有平台编号时，返回 `MISSING_INPUT`，由调用方取得规范化需求事实；不调用平台写工具。
5. 旧 `designType` 可按 `ARCHITECTURE/OVERVIEW/DETAILED/DELIVERY` 映射；与 `mode` 冲突时停止。

## 任务类型与文档命名

| 已取得的任务类型 | 设计模式 | 主文档一级标题 | 任务编号旁类型 |
| --- | --- | --- | --- |
| 架构设计 | `architecture` | `# 架构设计：<主题>` | `（架构设计）` |
| 概要设计 | `overview` | `# 概要设计：<主题>` | `（概要设计）` |
| 详细设计 | `detailed` | `# 详细设计：<主题>` | `（详细设计）` |

- 类型来源优先采用调用方已取得的明确任务类型；缺少类型时，可使用有来源的任务标题中的明确类型标记（如 `【概要设计】`）。两者不一致则停止并说明冲突。保留原始任务标题及来源，主题只去除已识别的类型前缀，避免重复。
- 需求正文出现抽数、字段、接口、SQL 等技术内容，不得改变已确定的任务类型；技术分析深度不能替代任务分类。类型未知或非这三类时不猜测类型码；无明确模式/意图则返回 `AMBIGUOUS_MODE`。
- 没有平台任务时，按已确定的设计模式命名，不编造任务编号或平台类型。用户正式模板也必须保持文件标题、任务类型标示与当前模式一致。
- `delivery` 是整理操作，不是第四种设计任务类型：只整理一种设计时沿用其类型标题；汇总多种设计时使用 `设计说明书：<主题>`，分别保留来源类型，不统一标成详细设计。来源类型冲突返回 `INCONSISTENT_DESIGN`。

## 按需加载

- 只读选定模式的首次文件；形成架构成果时读 [架构模板](template/architecture.md)，其余模式读 [共用设计模板](template/design.md)，不同时加载两份模板。
- `context` 已包含的事实直接复用；仅对缺口读取原始资料，保留来源。
- 用户提供正式模板时优先遵循它，并补齐当前模式的必要内容。
- 不预读其他模式；`delivery` 读取实际成果，不加载其他模式的执行指南。

## 共用执行与返回

1. 从背景、描述和范围整理需求及 `AC-n`；区分已验证事实、用户输入、设计假设与未决事项。
2. 按当前模式完成设计，只展开与本次范围相关的内容；缺少非关键资料可形成标明假设的草案，关键未决项返回 `BLOCKED_DECISION`。
3. 将编号需求/AC 映射到设计章节及建议验证方式；核对来源、上下游一致性、异常路径与可实施性。
4. 将完整正文写入 `output_path`，大型图表或结构化定义按需附加，不强制为每章建立文件。写入前检查已有内容，重名时保留原版本。
5. 返回 `mode`、`result`（`ready_for_review`、`draft` 或 `blocked`）、`artifact_paths`、`validation_summary`、`open_issues`；阻断时附 `failure_code`。`ready_for_review` 仅表示本次自检通过。

## 交付物与完成条件

每次设计执行必须交付实际文件，不能仅回复分析、目录或摘要。各模式的最小交付物如下，文件名可按用户规范调整：

| 模式 | 必交付文件 | 主文档必须包含 | 按需附加 |
| --- | --- | --- | --- |
| `architecture` | `architecture-design.md`、`validation-report.md` | 架构模板八章、组件边界与关键决策、质量要求及验证方式 | 架构图源文件、部署图、容量估算 |
| `overview` | `overview-design.md`、`validation-report.md` | 功能与模块、核心流程、领域/数据关系、接口概要及需求追溯 | 流程图、领域模型图、结构化功能清单 |
| `detailed` | `detailed-design.md`、`validation-report.md` | 工程变更对象、关键逻辑、适用接口/数据/事务设计及测试预期 | 接口定义、DDL 草案、时序图 |
| `delivery` | `design-document.md`、`validation-report.md`、`delivery-manifest.json` | 指定范围的设计汇总、来源版本与追溯关系 | 用户要求的 DOCX/PDF、图表与附件 |

- 文件写入 `output_path` 所指目录；缺省目录见输入契约。以上附件仅在设计需要或用户要求时生成，不为凑齐目录创建空文件。
- `validation-report.md` 记录本次范围、逐项需求/AC 的设计覆盖、实际检查与证据、问题等级及未决项；明确区分设计自检和建议后续测试。
- `delivery-manifest.json` 记录 `sources`（实际来源路径、已知版本）、`artifacts`（实际输出路径与格式）、`validation_report` 和 `open_issues`；未知版本为 null，不推定已批准。
- 图形若是理解设计所必需，须交付可维护源文件；交付主文档引用的附件均须存在且可读取。
- 用户指定 DOCX/PDF 等格式时，该格式也是必交付物。工具不足只能交付草案并返回 `OUTPUT_UNAVAILABLE`，不得以 Markdown 冒充目标格式完成。
- 返回前重新读取主文档、检查必交付文件与引用，确认正文非空且没有未替换占位符；逐项核对类型来源、mode、一级标题、任务编号旁类型及成果摘要一致，导出文件的封面/标题也须一致；不一致返回 `INCONSISTENT_DESIGN`，不得返回 `ready_for_review`；在回复中逐项提供文件链接、用途、检查结论与未决项。
- 必交付物缺失、关键冲突未解决或目标格式未验证时不得返回 `ready_for_review`。阻断时仍返回已有草案与问题报告，并列明缺失交付物，不创建虚假的成功文件。

## 调用与平台配置

- 平台技能名称使用 `dev-design`，通过 `mode` 区分模式，不配置四个独立 Skill；旧 `design` 名称需在调用方迁移，不能假设自动别名生效。
- 已有需求/版本标识随 `context` 保留；多需求或多版本无法确定本次范围时先澄清，不混合整理。
- 现有成果包路径可通过 `artifacts` 传入，输出位置由 `output_path` 指定，不强制迁移历史文件。
- 任务生命周期、审批与平台回填由调用方处理。本地成果生成不代表平台交付完成。
