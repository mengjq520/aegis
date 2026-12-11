---
name: design-spec
type: skill
description: >
  为 Dev Hub 正式设计任务提供三套独立的设计说明书模板与格式校验：概要设计（102）、详细设计（103）、架构设计（106）。
  按任务类型选用一套模板，成果统一为 technical-design.md。用于起草、修订或定稿设计正文；
  不负责 Dev Hub 回填、关闭任务或建单，也不用于需求分析（104）和开发任务。
disable-model-invocation: true
version: 1.0.0
status: candidate
responsibility: 按设计任务类型加载对应模板，约束设计正文结构并校验格式
targets: [claude, codex]
tier: core
risk: low
triggers:
  - 起草或修订 Dev Hub 概要设计（102）、详细设计（103）、架构设计（106）的 technical-design.md
  - 设计方案定稿前需要格式校验
inputs:
  - name: design_task_type
    required: true
    description: 当前设计任务类型编码（102／103／106），取自 get_task_info 回读
  - name: draft_path
    required: false
    description: 已有 technical-design.md 草稿绝对路径；缺省时按对应模板新建
outputs:
  - name: technical_design
    format: markdown file
    description: 通过 check_design.py 校验的 technical-design.md 绝对路径及 SHA-256
boundaries:
  - 三类设计互斥，一次任务只使用一套模板，只产生对应类型的设计成果
  - 模板是格式契约；章节标题、编号、顺序及表头按所选模板执行，不自行增加、删除或改名
  - 概要设计严格遵循公司《概要设计说明书》的九章结构
  - 详细设计严格遵循公司《详细设计说明书》的三章结构及模块设计十一项要点
  - 架构设计使用 Aegis 独立架构模板，不视为公司正式架构标准，不与业务解决方案模板合并
  - 只规定文档结构与表达方式；设计内容必须来自权威需求、目标版本代码和适用的正式资料
  - 不写流程运行信息、附件下载诊断、工时、任务门禁和版本基线推导过程
  - 未经核实的判断标记为 [推断]；代码事实注明真实文件路径及行号，不虚构类、方法、表或接口
  - 不写“已核实”标签，不把待确认内容写成既定事实
  - 不写入 Dev Hub；回填、附件、工时和建单由各自后续 Skill 负责
  - 本 Skill 只要求本次新写或修订的设计正文通过校验；模板落地前已定稿的历史文档不因未通过新校验而失效
failure_codes:
  - code: DESIGN_TYPE_UNKNOWN
    meaning: 任务类型不是 102／103／106，或无法从任务详情确认
  - code: DESIGN_FORMAT_INVALID
    meaning: check_design.py 退出码 1，按输出逐条修正
  - code: DESIGN_HAS_BLOCKING_QUESTION
    meaning: check_design.py 退出码 3，待确认表存在“待确认（阻塞）”，不得回填或建单
gates:
  - template-matches-task-type
  - format-check-passed
tags: [design, dev-hub, template]
updated: 2026-12-11
---

# design-spec — 设计说明书模板与格式校验

## 调用边界

由 aegis-mode 的 Dev Hub design playbook 在起草或修订 technical-design.md 时调用。成果文件名固定为 technical-design.md；下游 writeback、document-delivery 和 task-handoff 沿用该名称。

## 类型与模板

| 任务类型 | 设计说明书 | 模板 | 适用判断 |
|---|---|---|---|
| 102 | 概要设计说明书 | references/design-102-outline-template.md | 定义系统总体结构、模块职责、运行关系、接口及数据概要 |
| 103 | 详细设计说明书 | references/design-103-detailed-template.md | 明确模块输入、逻辑控制、输出、具体修改对象及实现细节 |
| 106 | 架构设计说明书 | references/design-106-architecture-template.md | 决定跨系统/模块边界、技术路线、数据责任、部署、安全及质量属性 |

## 执行步骤

1. **确认类型。** 以 get_task_info 回读的任务类型为准；不是 102／103／106 时停止。
2. **读取模板。** 只读取对应类型的一份模板，不同时加载其他设计模板。
3. **生成正文。**
   - 头部项目字段取自任务详情；编制日期使用当日；首版为 V1.0。公司固定字段只使用模板中维护的值，不猜测。
   - 需求范围、规则和编号来自 requirements.md；代码事实注明文件路径、类/方法及行号；其他设计依据注明来源、版本和位置。
   - 概要设计按公司九章结构表达系统层次、模块与需求映射、运行、接口、数据和功能概要，不展开代码级实现。
   - 详细设计按公司三章结构展开模块设计，保留十一项要点；输入项、逻辑控制、输出项必须明确，其余可选要点按实际需要填写或省略。涉及代码变更时，逻辑控制必须明确修改文件/类/方法、当前行为、目标修改及保留不变的行为。
   - 架构设计围绕业务、应用、数据、技术、集成、部署、安全和质量属性形成架构决策；不复制概要/详细设计的实现细节，不与业务解决方案合并。
   - 仅填写适用且有依据的内容；未明确的信息标记待确认，不编造数值、配置或实现细节。
   - 图优先使用 Mermaid，并在图下说明关键关系；已有图片登记真实相对路径。
   - 表头遵循模板。仅模板标注“可选/适用时”的章节可写“不涉及：依据”；其他必需章节无新增内容时填写“无”并说明沿用依据。不得留空单元格，也不得为通过校验编造数据。
4. **格式校验。** 运行：

   ```bash
   python3 "<design-spec 绝对路径>/scripts/check_design.py" "<technical-design.md 绝对路径>"
   ```

   - 退出码 0：格式通过。
   - 退出码 1：按错误逐条修正并重跑。
   - 退出码 2：文件不可读或设计类型无法识别。
   - 退出码 3：格式通过但存在“待确认（阻塞）”，不得回填或建单。
5. **交接。** 记录 technical-design.md 绝对路径和 SHA-256，交给后续 playbook。

## 模板维护

模板结构发生变化时，check_design.py 会直接读取 references 下的模板作为格式契约，无需另行维护章节清单。模板中的固定部门、密级和批准日期应由项目维护者依据公司实际值统一更新。
