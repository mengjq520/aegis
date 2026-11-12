---
name: dev-design
type: skill
description: >
  编写软件架构设计、概要设计、详细设计，或整理与汇出已有设计成果。
  进入设计前必须运行 scripts/preflight_task.py：先校验效能平台任务编号、需求关联、任务类型和状态；
  待启动才调用启动接口，已启动不重复，启动后回读，失败则停止。
  触发：架构方案、模块与业务流程设计、接口与数据详细设计、设计说明书、设计成果汇总。
  不回填平台。
version: 3.3.0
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
  - name: task_no
    required: true
    description: 效能平台任务编号。阶段一和阶段二只通过 scripts/preflight_task.py 使用它
  - name: requirement_id
    required: false
    description: 关联需求编号。传入时必须与平台关联一致；不传时仅在平台只返回一个需求编号时继续
  - name: mode
    required: false
    description: architecture、overview、detailed 或 delivery；缺省按脚本返回的任务类型识别，再与明确意图核对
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
    description: 不使用。设计成果路径只由 scripts/design_output_path.py 生成，调用方不得改写目录名或主文档文件名
  - name: operation
    required: false
    description: 仅用于识别旧 delivery 调用；REGISTER_AND_PREPARE 只整理本地成果，EXECUTE/RESUME 不在本 Skill 执行
  - name: document_template
    required: false
    description: 用户指定的设计文件模板；未提供时使用包内模板
outputs:
  - name: design_result
    format: both
    description: 设计文件、自检结论及结构化交接资料；不表示审批或平台交付完成
boundaries:
  - 阶段一和阶段二只运行 scripts/preflight_task.py；禁止直接调用 get_task_info、get_task_list、start_task
  - 脚本未通过时停止，不进入阶段三
  - 一次调用只进入一种模式，不自动继续其他设计阶段或平台回填
  - 只生成本地设计成果，不修改业务代码、不执行数据库变更、不回填任务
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
    meaning: 无法写入成果，或用户要求的格式缺少生成与验证能力
  - code: OUTPUT_CONFLICT
    meaning: 同一任务目录存在多个候选主文档，或已有主文档与本次文件名不一致，必须先核实
  - code: BLOCKED_INPUT
    meaning: 缺少任务编号、产品线，或关联多个需求未消歧
  - code: BLOCKED_TASK
    meaning: 任务不存在、编号或需求不一致、类型不是设计任务，或状态不允许继续
  - code: BLOCKED_TASK_START
    meaning: 启动失败，或回读后仍未进入进行中或开发中
  - code: BLOCKED_TASK_ADAPTER
    meaning: 缺少 dev-hub 配置、凭证，或平台调用失败
gates:
  - none
---

# 软件设计

先完成任务校验和启动，再进入一种设计模式。平台编号不是设计正文。

## 阶段一和阶段二：任务校验与启动

这两阶段只运行本 Skill 目录下的 `scripts/preflight_task.py`。禁止直接调用效能平台工具，也禁止用手写请求代替该脚本。

```bash
python3 scripts/preflight_task.py \
  --task-no "$task_no"
```

已有关联需求、产品线或调用方指定的设计类型时追加 `--requirement-id`、`--product-no`、`--design-type`。未传产品线时，脚本读取当前项目 `CLAUDE.local.md` 的 `devProducts`，逐个查询直到命中。

阶段一，脚本内完成：

1. `get_task_info(task_number)` 获取当前任务。
2. `get_task_list(tproduct_id, task_nums, page_num, page_size)` 读取状态和类型。`modifyStatus` 只认列表，不认详情，也不认标题。
3. 校验任务编号与 `task_no` 一致。
4. 校验关联需求：传入的需求编号必须命中；未传入时只能有一个关联需求。
5. 校验任务类型必须是架构设计、概要设计或详细设计中的一种。
6. 校验当前 `modifyStatus`。缺失或未知码不得当成待启动。

阶段二，仍由同一脚本完成：

| modifyStatus | 动作 |
| --- | --- |
| `0` 待启动 | 调用一次 `start_task(task_nums)` |
| `1` 进行中、`4` 开发中 | 不重复启动 |
| 其他 | 停止，不进入阶段三 |

启动调用之后必须再次 `get_task_list`。回读为 `1` 或 `4` 才算启动成功。启动超时、报错或结果不确定时只回读一次，禁止第二次启动。回读失败返回 `BLOCKED_TASK_START` 并停止。

通过条件同时满足才进入阶段三：退出码为 `0`，输出 JSON 的 `verified` 为 `true`，`after_raw_status` 为 `1` 或 `4`。保存这份 JSON。没有脚本输出不得设计。

## 阶段三：执行软件设计

用脚本返回的 `type_name` 识别设计类型，加载对应模板，完成设计并写出完整成果。显式 `mode` 或用户请求与该类型冲突时返回 `AMBIGUOUS_MODE`，不改类型。

| 脚本返回的任务类型 | mode | 首次只读文件 | 模板 |
| --- | --- | --- | --- |
| 架构设计 | `architecture` | [architecture.md](references/architecture.md) | [architecture.md](template/architecture.md) |
| 概要设计 | `overview` | [overview.md](references/overview.md) | [design.md](template/design.md) |
| 详细设计 | `detailed` | [detailed.md](references/detailed.md) | [design.md](template/design.md) |

用户明确要求整理已有成果时进入 `delivery`，读取 [delivery.md](references/delivery.md)，模板仍用 [design.md](template/design.md)。阶段一和阶段二已经通过才允许整理。整理不改成重新设计。

## 模式路由

| 用户意图 | 模式 | 首次只读文件 | 完成条件 |
| --- | --- | --- | --- |
| 系统边界、技术选型、数据流、部署与容量架构 | `architecture` | [architecture.md](references/architecture.md) | 形成有依据的边界、方案决策及风险 |
| 功能拆分、模块、业务流程、领域与接口概要 | `overview` | [overview.md](references/overview.md) | 需求可追溯到模块、流程与接口 |
| 工程变更、接口字段、数据结构、事务与实现逻辑 | `detailed` | [detailed.md](references/detailed.md) | 说明实现位置、处理逻辑及验证方式 |
| 设计成果整理与汇出：汇总已有设计、统一术语、编排说明书 | `delivery` | [delivery.md](references/delivery.md) | 返回本地文件与一致性检查结果 |

路由规则：

1. 生成设计时，按阶段三的表把脚本返回的 `type_name` 映射为模式。合法显式 `mode` 或用户明确请求若与该类型冲突，返回 `AMBIGUOUS_MODE`，列明来源与冲突，不静默覆盖。没有脚本返回的任务类型时停止，不按需求正文猜测。`delivery` 只整理已有成果，来源任务类型用于命名与一致性检查，不将整理操作改成重新设计。
2. 模式非法、意图不明或显式模式与明确请求冲突时，返回 `AMBIGUOUS_MODE` 并询问；不凭需求正文中的关键词切换模式。
3. 同时要求多种模式时，只执行有明确先后顺序的第一项；没有顺序则询问，不自行串联整个生命周期。
4. 没有 `task_no` 时返回 `BLOCKED_INPUT`。有任务编号时必须先跑前置脚本；待启动由脚本调用启动接口。脚本失败后不查询需求正文来继续设计。
5. 旧 `designType` 可按 `ARCHITECTURE/OVERVIEW/DETAILED/DELIVERY` 映射；与 `mode` 冲突时停止。

## 任务类型与文档命名

| 已取得的任务类型 | mode | 主文档一级标题 | 任务编号旁类型 |
| --- | --- | --- | --- |
| 架构设计 | `architecture` | `# 架构设计：<主题>` | `（架构设计）` |
| 概要设计 | `overview` | `# 概要设计：<主题>` | `（概要设计）` |
| 详细设计 | `detailed` | `# 详细设计：<主题>` | `（详细设计）` |

- 类型来源是前置脚本返回的 `type_name`。调用方另外给出的任务类型或标题类型标记与它不一致时停止并说明冲突。保留原始任务标题，主题只去除已识别的类型前缀，避免重复。
- 需求正文出现抽数、字段、接口、SQL 等技术内容，不得改变已确定的任务类型；技术分析深度不能替代任务分类。正文也须遵循所选模式的范围与深度，不能只改标题而保留另一模式的正文。类型未知或非这三类时不猜测类型码；无明确模式/意图则返回 `AMBIGUOUS_MODE`。
- 文档中的任务编号和设计类型使用脚本核对后的结果，不编造。用户正式模板也必须保持文件标题、任务类型标示与当前模式一致。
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
4. 用 `scripts/design_output_path.py` 确定主文档路径后写入完整正文。独立图文件写入该目录的 `diagrams/`。正文内嵌 Mermaid 可以保留。不另建版本文件。
5. 返回 `mode`、`result`（`ready_for_review`、`draft` 或 `blocked`）、主文档实际路径、`diagrams/` 文件清单、`validation_summary`、`open_issues`。报告中的路径必须与磁盘文件一致。阻断时附 `failure_code`。`ready_for_review` 仅表示本次自检通过。

## 交付物与完成条件

每次设计执行必须交付实际文件，不能仅回复分析、目录或摘要。路径和文件名不得改写。各模式的最小交付物如下：

| 模式 | 必交付文件 | 主文档必须包含 | 按需附加 |
| --- | --- | --- | --- |
| `architecture` | 一份架构设计文档 | 架构模板八章、组件边界与关键决策、质量要求及验证方式 | 架构图源文件、部署图、容量估算 |
| `overview` | 一份概要设计文档 | 功能与模块、核心流程、领域/数据关系、接口概要及需求追溯 | 流程图、领域模型图、结构化功能清单 |
| `detailed` | 一份详细设计文档 | 工程变更对象、关键逻辑、适用接口/数据/事务设计及测试预期 | 接口定义、DDL 草案、时序图 |
| `delivery` | 一份设计说明书 | 指定范围的设计汇总、来源版本与追溯关系 | 用户要求的 DOCX/PDF、图表与附件 |

- 架构设计、概要设计和详细设计只写入下面的固定位置。先运行 `scripts/design_output_path.py --project-dir <项目根> --task-no <任务编号> --design-type <架构设计|概要设计|详细设计> --requirement-title <真实需求标题>`。脚本返回 `ok=false` 或退出码非 0 时停止，返回 `OUTPUT_CONFLICT` 或输入错误，不得自行另选路径。
- 任务目录：`docs/design/{任务编号}-{设计类型}/`。目录名只有这两段，不得追加需求简称、流程编号、执行批次、时间戳或版本号。
- 主文档：`{任务编号}-{需求简称}-{设计类型}.md`。需求简称只来自真实需求标题，去掉换行、路径分隔符和文件名非法字符；去完后为空就停止，不得编造简称。
- 同一任务、同一设计类型再次执行时，复用该目录并更新原主文档。不创建「最终版」「新版」「副本」或带版本号的平行文件。目录里已有多个候选主文档，或唯一主文档与本次文件名不一致时，先核实，不得覆盖或另存。
- 三种设计类型使用三个目录，不得写进同一个目录互相覆盖。
- 独立图文件只放该目录的 `diagrams/`。主文档用相对路径引用，例如 `diagrams/系统架构图.svg`。正文内嵌 Mermaid 可以保留。只画当前设计和需求需要的图，不为凑数生成无关图。
- 不生成 Word、PDF 或 ZIP，除非用户当次明确要求。以上附件仅在设计需要时生成，不为凑齐目录创建空文件。
- 一次调用只交付一份文档：架构设计、概要设计、详细设计或设计说明书。需求覆盖、证据、自检结论、问题等级与未决项写在该文档的验证章节，并区分设计自检和建议后续测试。不另建验证报告，不为凑齐目录再建清单文件。
- 成果正文只使用设计类型中文名：架构设计、概要设计、详细设计、设计说明书。不得把 mode 取值或「设计模式」「当前模式」写进正文。图表标题和给用户的说明同样适用。返回给调用方的 `mode`、`failure_code`、`validation_summary` 只留在调用返回中，不另写文件。
- 图形若是理解设计所必需，独立文件放入 `diagrams/`，主文档引用必须能从主文档所在目录解析到真实文件。
- 只有用户当次明确要求 DOCX、PDF 或 ZIP 时才生成该格式。工具不足时返回 `OUTPUT_UNAVAILABLE`，不得用 Markdown 冒充该格式已经完成。
- 返回前重新读取主文档、检查必交付文件与引用，确认正文非空且没有未替换占位符；逐项核对类型来源、设计类型中文名、一级标题、任务编号旁类型、正文范围及成果摘要一致（整理汇出按汇总范围核对来源类型）。内部 mode 只用于这次核对，不写入正文；正文若出现实现过程标识，同样视为不一致。导出文件的封面/标题也须一致；不一致返回 `INCONSISTENT_DESIGN`，不得返回 `ready_for_review`；在回复中逐项提供文件链接、用途、检查结论与未决项。
- 必交付物缺失、关键冲突未解决或目标格式未验证时不得返回 `ready_for_review`。阻断时仍返回已有草案与问题报告，并列明缺失交付物，不创建虚假的成功文件。

## 调用与平台配置

- 平台技能名称使用 `dev-design`，通过 `mode` 区分模式，不配置四个独立 Skill；旧 `design` 名称需在调用方迁移，不能假设自动别名生效。
- 已有需求/版本标识随 `context` 保留；多需求或多版本无法确定本次范围时先澄清，不混合整理。
- 已有成果可通过 `artifacts` 传入供核对。本次不迁移、重命名或删除历史设计成果。新的架构、概要、详细设计仍写入上述固定目录。
- 当前任务的校验和启动由 `scripts/preflight_task.py` 完成。审批与平台回填仍由调用方处理。本地成果生成不代表平台交付完成。

## 向交付节点交接

独立调用仍按原完成条件返回。外层 Workflow 串接 `design-delivery` 时，在调用返回中增加 `handoff`，不为交接另建成果包或品质报告：

- `task_no`、`requirement_id`、`product_no`、`task_title`、`design_type`：来自前置脚本与实际来源；`design_type` 使用架构设计、概要设计、详细设计。
- `requirement_title`：真实需求标题，保留来源；任务标题与需求标题不能互相替代。
- `artifact_path`、`diagram_paths`：已重新读取的实际文件路径。
- `design_revision`：有实际版本来源则传值及来源；没有则为 `null`，不得编造版本。
- `self_check`：对象，含 `status`（`ready_for_review`、`draft` 或 `blocked`）、检查结论与 `open_issues` 数组。
- `acceptance`：已有正式验收时传递 `status=accepted`、真实 `evidence_path` 及其绑定的 `artifact_identity`（成果修订或实际内容指纹）；没有则为 `null`。保留原始证据，不以自检、文件存在或平台启动状态推定验收通过。

`ready_for_review` 允许 Workflow 进入审查节点，不允许直接视为正式交付许可。文件哈希与交付清单由交付节点从实际文件计算、建立。本 Skill 不呼叫后续 Skill。
