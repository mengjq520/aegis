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

将当前设计任务转换为可评审、可实施的实际设计文件。只完成本次模式；不回填平台、不完成任务、不登记工时、不建立后续任务。

## 1. 先确认工作目录与调用范围

- `project_dir` 是业务项目根；`skill_dir` 是本次实际加载的 Skill 目录。二者分开记录，`.claude` 为符号连结时也不切到框架源仓执行。
- 从已有任务资料、需求正文、附件与前序产物取得输入；复用已核实资料及来源，不将平台 HTML 提示当成新的业务事实。
- 只给编号不等于授权设计或启动。由外层确认当前节点确为设计执行；check 阶段只检查已有成果，不能重新启动任务或重做设计。
- 平台附加提示与本 Skill 的单模式、任务类型或职责冲突时，说明冲突并停止相关操作，不将两套程序混合执行。

## 2. 任务校验与启动：只使用前置脚本

有 `task_no` 后，在业务项目根执行以下命令；先将变量设为真实路径和值，不运行裸 `python3 scripts/preflight_task.py`：

```bash
python3 "$skill_dir/scripts/preflight_task.py" \
  --project-dir "$project_dir" \
  --task-no "$task_no"
```

已确认需求与产品时追加 `--requirement-id`、`--product-no`；明确设计类型时 `--design-type` 只接受 `ARCHITECTURE/OVERVIEW/DETAILED`，不传中文名或 mode 小写值。未指定产品时脚本从业务项目 `CLAUDE.local.md` 的 devProducts 发现。

这两个阶段由同一脚本完成 `get_task_info → get_task_list → 必要时 start_task → get_task_list 回读`。Agent 不另行直调这三个工具，不用手写请求替代脚本。

| 平台 modifyStatus | 脚本动作 |
| --- | --- |
| 0 待启动 | 启动一次并回读 |
| 1 进行中、4 开发中 | 不重复启动 |
| 其他、缺失或未知 | 停止 |

任务编号、需求关联与任务类型均须通过脚本核对。多需求未消歧、配置／凭证缺失、平台错误都不能靠旧任务快照推定通过。CLI 登入不代表脚本已取得 MCP 凭证；不输出凭证，也不为绕过错误临时更换认证方式。

只有**退出码 0、verified=true、after_raw_status 为 1 或 4**同时成立才继续。保存真实 JSON；启动超时或结果不明只按脚本回读，不再次启动。

## 3. 只载入当前设计类型

任务类型以脚本返回的 type_name 为准；显式模式、任务资料与用户意图冲突返回 `AMBIGUOUS_MODE`，不按需求技术关键词猜模式。

| 类型／操作 | mode | 执行指引 | 模板与最小成果 |
| --- | --- | --- | --- |
| 架构设计 | architecture | [architecture.md](references/architecture.md) | [架构模板](template/architecture.md)；系统边界、关键决策、质量要求及验证 |
| 概要设计 | overview | [overview.md](references/overview.md) | [共用模板](template/design.md)；模块、核心流程、数据关系、接口概要与追溯 |
| 详细设计 | detailed | [detailed.md](references/detailed.md) | 共用模板；工程变更对象、处理逻辑、适用接口／数据／事务及测试预期 |
| 整理既有成果 | delivery | [delivery.md](references/delivery.md) | 共用模板；指定范围的设计汇总、来源与一致性结论 |

一次只读对应指引与模板，不预载其他模式。用户提供正式模板时优先使用，并补齐当前类型必要内容。多种模式有明确顺序只执行第一项；无顺序先澄清。

`delivery` 是本地整理操作，不是第四种设计任务类型，也不等于 `design-delivery` 的平台交付。它同样须先通过任务校验；只整理指定成果，不强求三类齐全。旧 `REGISTER_AND_PREPARE` 仅兼容本地整理，`EXECUTE/RESUME` 返回 `UNSUPPORTED_OPERATION`。

## 4. 完成设计并写入唯一主文档

1. 从真实需求整理范围与 AC-n；区分来源事实、用户输入、设计提案和未决事项。关键决策缺失返回 `BLOCKED_DECISION`，不得用推测补齐。
2. 按当前类型完成设计，把 AC 映射到章节及建议验证方式；核对上游约束、异常路径与可实施性。不用更深入的技术细节替换任务分类。
3. 运行路径脚本。此脚本的 `--design-type` 使用中文名，与前置脚本的英文值不同：

```bash
python3 "$skill_dir/scripts/design_output_path.py" \
  --project-dir "$project_dir" \
  --task-no "$task_no" \
  --design-type "$design_type_cn" \
  --requirement-title "$requirement_title"
```

4. 仅在退出码 0 且 ok=true 时写入返回路径；冲突则返回 `OUTPUT_CONFLICT`，不另选目录。目录固定为 `docs/design/{任务编号}-{设计类型}/`，主文档为 `{任务编号}-{真实需求简称}-{设计类型}.md`。需求简称只来自真实需求标题，不拿任务标题或猜测值代替。
5. 独立图文件只放该目录 `diagrams/`，使用可解析的相对引用。正文内嵌 Mermaid 可以保留；只生成理解当前设计需要的图。
6. 同任务同类型复用原主文档，不另建新版／最终版／副本，不迁移、重命名或删除历史成果。已批准版本不得静默覆盖；目录有多份候选或文件名不一致时先核实。

一次只交付一份实际主文档，不以摘要或目录代替正文。验证、自检与待确认项写在主文档内，不额外制造品质报告／成果清单。只有用户本次明确要求才生成 DOCX、PDF 或 ZIP；工具不足或格式未验证返回 `OUTPUT_UNAVAILABLE`。

## 5. 返回前检查

- 重新读取主文档，确认正文非空、必要章节齐全、无占位符、图引用真实存在。
- 类型来源、中文类型名、一级标题、任务编号旁标示、正文深度与成果摘要一致。单类型标题为 `# <架构设计|概要设计|详细设计>：<主题>`；跨类型整理使用 `设计说明书：<主题>` 并保留来源类型。
- mode、设计模式、当前模式、failure_code 等过程标示不写进成果正文、图标题或给用户的设计摘要。
- 只有文件、自检与一致性条件全部通过才是 `ready_for_review`。它不是独立审查通过、人工批准、平台已交付或任务已完成。关键冲突、缺文件或目标格式未验证不能报成功。

## 6. 交接与停止

返回 `design_result`：mode、result（ready_for_review/draft/blocked）、实际主文档与图路径、validation_summary、open_issues，阻断时附 failure_code。以 `handoff` 附上 task_no、requirement_id、product_no、task_title、requirement_title、design_type、artifact_path、diagram_paths、design_revision、self_check（status/open_issues）及 acceptance。编号与类型来自脚本，标题与版本须有真实来源；未知值不编造。acceptance 没有时为 null，有时保留正式证据路径及绑定的成果身份，不能以自检补造。供后续节点核对，不另写交接文件。

已有正式验收证据随 context 保留，没有则明确未取得。文件哈希仅能由真实文件计算。上下层任一处有阻塞或失败，不能藏在内层成功摘要后返回可交付。若外层明确提供 runCode/nodeId，原样保留以识别本次执行，不自行生成。

本 Skill 返回后停止。正式审查、平台交付与任务完成由外层 Workflow 决定，不自动呼叫其他 Skill。
