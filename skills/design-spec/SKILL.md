---
name: design-spec
description: 根据有效需求和目标版本分析、编写或修订概要（102）、详细（103）、架构（106）设计说明书；只读调查和本地设计，不回填、不建单。
---

# 设计说明书

根据任务详情回读的类型，只加载一份模板。仅修订格式时不重做未受影响的设计。

需要开展设计分析时，先核实有效需求定稿和目标版本；缺定稿按需使用 [artifact-recovery](../artifact-recovery/SKILL.md)，源码基线按需用 [version-baseline](../version-baseline/SKILL.md) 的只读契约。缺关键证据仅暂停依赖结论。Dev Hub 设计定稿的 before/after design 按 [动作回执](../dev-hub-task-handoff/references/gates.md) 核对需求及设计清单，不因格式通过认定业务结论成立。

围绕需求编号追踪调用链、接口、数据和配置，记录目标版本现状证据。按实际疑点选择 Knowledge、SVN、图谱或实际数据库元数据；跨边界设计按需使用 architect。明确差距、修改对象、依据、保留范围、依赖及可验证断言；按影响核对异常、事务、并发、幂等、性能、安全、兼容和部署。关键冲突先补证。结论确定后再加载对应模板；定稿按 [唯一来源](../principle-one-source/SKILL.md) 登记。类型不明或不在下表时返回 DESIGN_TYPE_UNKNOWN。

| 类型 | 模板 |
| --- | --- |
| 102 | [概要设计](references/design-102-outline-template.md) |
| 103 | [详细设计](references/design-103-detailed-template.md) |
| 106 | [架构设计](references/design-106-architecture-template.md) |

按所选模板的填写说明组织需求编号、现状证据、变更与验证点。保留修改记录，沿用项说明依据。推断标 [推断]，未知项标待确认。图优先用 Mermaid 并说明关键关系，已有图片用真实相对路径。正文省略流程日志、工时、门禁和附件下载过程。

新写或修订后运行 `python3 "<技能目录>/scripts/check_design.py" "<technical-design.md 绝对路径>" --type <任务类型>`。返回绝对路径、SHA-256、退出码和未决项。

- 0 表示格式通过。草稿自检可用 `--allow-draft`，定稿校验须移除该参数。
- 1 表示 DESIGN_FORMAT_INVALID，按报错修正并复验。
- 2 表示文件不可读或类型无法识别，复核路径和类型。
- 3 表示草稿或存在阻塞项，有阻塞项时报告 DESIGN_HAS_BLOCKING_QUESTION。两者均不得回填或建单。
