---
name: document-delivery
description: 核实交付字段、任务状态和工时，按明确授权收尾；用于需求/设计关闭、开发交付及 REL-03，设计 REL-03 只核查回执。
---

# 任务收尾

根据 [完成接口](references/contract.md) 核对任务、产品配置、实际交付和已有工时。缺有效需求或设计定稿时按需用 [artifact-recovery](../artifact-recovery/SKILL.md)。设计 REL-03 只核查回填、关闭、工时和开发建单回执，缺项单列，不重复写入。仅执行获授权的动作，逐项按 [动作回执](../dev-hub-task-handoff/references/gates.md) 执行 before 和 after。

- 开发回填用 release，先核实真实变更及自测证据，按需用 deslop 清理变更，冻结并逐项回读交付字段。完成开发用 finish，核实允许的状态及已确认字段后调用 finish_develop_task。
- 需求和设计关闭用 close，已完成时跳过。104 关闭前按动作回执核验 requirement 清单，存在业务阻塞不关闭；设计需字段和附件均已核实。finish_task 的拒绝只按 [交接回执](../dev-hub-task-handoff/references/receipt.md) 处理例外。
- 补登工时用 workload，先按真实日期补历史差额。完成接口同时登记工时，回读后只补已核实的正差额。

分别返回字段、状态、工时和原始回执。未确认的结果不得按成功处理。Git 提交只在身份、字段、实际变更范围已核实且获得明确提交授权时使用 [git-commit](../git-commit/SKILL.md)，独立回报 Git 结果与关闭失败；不推送。
