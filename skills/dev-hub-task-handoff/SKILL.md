---
name: dev-hub-task-handoff
description: 按有效需求选定后继设计类型、按设计拆分开发任务草稿，或按授权创建、绑定、启动后继任务并核验回执；仅拆分不写平台。
---

# 后继任务

仅处理当前目标，草稿、建单、绑定、启动各自独立；不因发现后继任务而扩大授权。缺定稿时按需用 [artifact-recovery](../artifact-recovery/SKILL.md)。

- 104 派生设计时核实需求定稿和目标基线，按 [设计深度](../principle-design-depth/SKILL.md) 选定一种类型，草稿说明目标、范围、选型依据及验收边界。基线缺失时依该原则注明限制。进入建单前按 [动作回执](references/gates.md) 核验 requirement 清单。
- 设计拆开发时核实唯一设计定稿，按模块拆成可独立验证的变更；每项含名称、对象、现状与目标、范围、依赖、验收编号和验证方法。每个变更点只归属一个任务。Dev Hub 草稿按动作回执执行 before/after dev-task；仅拆分到此结束，不写平台。
- 建单前核实来源实际状态、文档与交接证据；设计来源字段和附件须均已核实。缺少必要前置时按授权补办或报告阻塞，不自动关闭任务；例外只按 [交接回执](references/receipt.md) 裁决。

按 [平台契约](references/contract.md) 处理指定动作。create、bind、start 各自执行 [动作回执](references/gates.md) 的 before 和 after。单独启动既有任务时直接核实身份、待启动状态和启动回读。

1. 建单前，按 [交接回执](references/receipt.md) 为每个目标生成 task-handoff.json，运行 `python3 scripts/check_handoff.py <task-handoff.json>`。逐页查重，唯一匹配则复用，作废记录仅作历史，冲突时暂停。不并发建单。
2. 创建后回读身份和字段。需要绑定时核实唯一模板并回查绑定。需要启动时仅对待启动任务操作。已有相符结果直接复核。
3. 跨节点交接时回读实际状态，将业务任务号和来源摘要交给下一节点。取得接收证据后用 `--release` 复验。非零退出停止依赖动作，警告按回执契约保留原始拒绝及真实状态。
