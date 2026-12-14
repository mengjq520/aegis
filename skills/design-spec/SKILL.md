---
name: design-spec
description: 将已确定的设计结论编写或修订为概要（102）、详细（103）、架构（106）technical-design.md，并校验格式；不承担设计调查、回填或建单。
---

# 设计说明书

根据已核实的设计任务类型，只加载一份模板。类型不明或不在下表时返回 DESIGN_TYPE_UNKNOWN。仅修订格式时不重做设计分析。

| 类型 | 模板 |
| --- | --- |
| 102 | [概要设计](references/design-102-outline-template.md) |
| 103 | [详细设计](references/design-103-detailed-template.md) |
| 106 | [架构设计](references/design-106-architecture-template.md) |

按所选模板的填写说明组织需求编号、现状证据、变更与验证点。保留修改记录，沿用项说明依据。推断标 [推断]，未知项标待确认。图优先用 Mermaid 并说明关键关系，已有图片用真实相对路径。正文省略流程日志、工时、门禁和附件下载过程。

新写或修订后运行 `python3 "<技能目录>/scripts/check_design.py" "<technical-design.md 绝对路径>" --type <任务类型>`。返回绝对路径、SHA-256、退出码和未决项。

- 0 表示格式通过。格式通过只证明形式，实质核对见 [形式不等于实质](../principle-form-is-not-substance/SKILL.md)。草稿自检可用 `--allow-draft`，定稿校验须移除该参数。
- 1 表示 DESIGN_FORMAT_INVALID，按报错修正并复验。
- 2 表示文件不可读或类型无法识别，复核路径和类型。
- 3 表示草稿或存在阻塞项，有阻塞项时报告 DESIGN_HAS_BLOCKING_QUESTION。两者均不得回填或建单。
