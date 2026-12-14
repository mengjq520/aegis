---
name: design-spec
type: skill
description: >
  为 Dev Hub 正式设计任务提供固定的设计说明书模板与格式校验：概要设计（102）、详细设计（103）、架构设计（106）
  各对应一套公司模板，成果统一落为 `technical-design.md`。用于起草、修订或定稿设计方案正文时；
  不负责回填 Dev Hub、关闭任务或建单，也不用于需求分析（104）和开发任务。
disable-model-invocation: true
version: 1.0.0
status: candidate
responsibility: 按设计任务类型选定公司设计模板，约束 technical-design.md 的章节、表头与填写口径，并校验格式
targets: [claude, codex]
tier: core
risk: low
triggers:
  - 起草或修订 Dev Hub 概要设计（102）、详细设计（103）、架构设计（106）任务的 technical-design.md
  - 设计方案定稿前需要格式校验
inputs:
  - name: design_task_type
    required: true
    description: 当前设计任务的类型编码（102／103／106），取自 get_task_info 回读，不凭任务标题推断
  - name: draft_path
    required: false
    description: 已有的 technical-design.md 草稿绝对路径；缺省时由本 Skill 从模板新建
outputs:
  - name: technical_design
    format: markdown file
    description: 通过 check_design.py（退出码 0）的 technical-design.md 绝对路径及 SHA-256
boundaries:
  - 模板是格式契约：章节标题、编号、顺序和表格表头固定，不增删、改名；校验脚本直接读取模板，不另存一份章节清单
  - 类型由任务详情决定，一个设计任务只用一套模板；不为凑格式改变设计类型
  - 只规定“怎么写成文”，不规定设计内容本身；内容仍须来自权威需求、目标版本代码与同版本正式设计
  - 不写入 Dev Hub；回填、附件、工时与建单分别由 design-plan-writeback、document-delivery、dev-hub-task-handoff 负责
  - 设计文档只写设计事实与决策，不写流程运行信息、下载诊断、工时、任务门禁、版本基线推导过程
  - 未经核实的判断用 `[推断]` 标出，不使用“已核实”标签
  - 模板落地前已定稿的既有 technical-design.md 不因未通过本校验而被判无效；只有本次新写或修订的正文须通过
failure_codes:
  - code: DESIGN_TYPE_UNKNOWN
    meaning: 任务类型不是 102／103／106，或无法由任务详情确认
  - code: DESIGN_FORMAT_INVALID
    meaning: check_design.py 退出码 1，格式未通过，按输出逐条修正后重跑
  - code: DESIGN_HAS_BLOCKING_QUESTION
    meaning: check_design.py 退出码 3，待确认表存在“待确认（阻塞）”，设计待确认，不回填、不建单
gates:
  - template-matches-task-type
  - format-check-passed
tags: [design, dev-hub, template]
updated: 2026-12-07
---

# design-spec — 设计说明书模板与格式校验

## 调用边界

由 `aegis-mode` 的 Dev Hub design playbook 在起草或修订 `technical-design.md` 时调用。成果文件名固定为 `technical-design.md`，下游的 `design-plan-writeback`、`dev-hub-task-handoff` 与 `recovery_manifest` 沿用该名称，不因模板而改名。

## 类型与模板

| 任务类型 | 设计说明书 | 模板 | 适用判断（取自 intake 的设计类型选择） |
| --- | --- | --- | --- |
| 102 | 概要设计说明书 | `references/design-102-outline-template.md` | 范围明确，主要定义方案组成、模块职责、主流程及模块间关系 |
| 103 | 详细设计说明书 | `references/design-103-detailed-template.md` | 架构与模块边界已有依据，需明确接口契约、数据结构、算法／处理步骤、状态转换或模块内实现规则 |
| 106 | 架构设计说明书 | `references/design-106-architecture-template.md` | 需决定跨系统／跨模块边界、技术路线、部署拓扑、数据所有权、可用性／安全边界等架构决策 |

## 步骤

1. **确认类型。** 调用方传入 `get_task_info` 回读的任务类型。不是 102／103／106 时报告 `DESIGN_TYPE_UNKNOWN`，不选模板。
2. **读模板。** 只读该类型的一份模板。模板中的 `> 填写说明` 是写作指引，`【填写…】` 是待填内容，二者定稿前必须清除。
3. **起草。** 把模板复制为 `technical-design.md` 并逐章填写：
   - 头部字段：项目名称、项目简称、项目编号、编制人员取自任务详情；编制日期取当日；文档版本首版 `V1.0`；批准人平台未提供时写“未提供”。编制部门、文档密级、模板批准日期是固定值，只在模板里统一维护，不由模型猜测。
   - 修订：在“文档修改记录”表末追加一行，版本递增，不改动已有行。
   - 内容依据：需求范围与验收条件来自 `requirements.md` 的编号（FR／BR／EX／API／AC），概要设计“对应需求”列写这些编号；代码事实写 `文件:行号`。
   - 可选章节（标题带“（可选）”或“（适用时）”，另加架构设计 8.4）不涉及时写“不涉及：<依据>”，不得删除标题；其余章节不得写“不涉及”。
   - 表格表头固定，至少一行数据，无空单元格，无内容写“无”。
   - 详细设计第 2 章每个模块一个 `2.k` 小节（k 从 1 连续递增），按 2.k.1～2.k.11 展开，输入项、逻辑控制、输出项必备，其余带（可选）的要点可整节省略；概要设计的 3.2.x、4.1.x 小节同样按编号连续递增。
4. **校验。** 运行：

   ```bash
   python3 "<design-spec 绝对路径>/scripts/check_design.py" "<technical-design.md 绝对路径>"
   ```

   退出码 1：按输出逐条修正并重跑（`DESIGN_FORMAT_INVALID`）。退出码 3：格式通过但存在“待确认（阻塞）”（`DESIGN_HAS_BLOCKING_QUESTION`）。退出码 2：文件不可读或类型无法识别。退出码 0 才算定稿。校验以模板为唯一契约，改模板即改契约，无需同步脚本。
5. **交接。** 定稿后记录绝对路径与 SHA-256，交给 playbook 登记进 `recovery_manifest`。

## 维护固定值

三套模板头部与“模板版本信息”里的 `编制部门`、`文档密级`、`批准日期` 目前是“未提供”。填入公司实际值后，所有新设计文档自动沿用；校验脚本在值仍为“未提供”时只给出提示，不阻断。
