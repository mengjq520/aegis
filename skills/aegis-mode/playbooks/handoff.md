**输入** 来源任务及所选动作需要的定稿、工时或后继草稿。
**输出** 各动作回执及每个后继的 task-handoff.json。
**授权范围** 只执行明确授权的关闭、工时、建单、绑定或启动；草稿不等于建单授权。
**完成条件** 所选动作已回读，跨节点交接须通过 check_handoff.py --release。

1. 单独绑定或启动既有任务直接使用 [后继任务](../../dev-hub-task-handoff/SKILL.md)，到此结束。涉及关闭或创建时核实有效定稿；缺稿按需用 [定稿恢复](../../artifact-recovery/SKILL.md)。设计来源核实字段与附件均 READY。
2. 按授权用 [任务收尾](../../document-delivery/SKILL.md)，仅 [交接回执](../../dev-hub-task-handoff/references/receipt.md) 允许的拒绝可带警告继续。无后继动作即结束。
3. 104 派生设计时核对 [目标基线](../../version-baseline/SKILL.md)，按 [设计深度](../../principle-design-depth/SKILL.md) 选择一种类型，写明理由、目标、范围及验收边界；基线缺失依原则注明限制。设计转开发由 [后继任务](../../dev-hub-task-handoff/SKILL.md) 按定稿生成独立草稿，已有有效草稿复用。
4. 对获授权的草稿调用 [后继任务](../../dev-hub-task-handoff/SKILL.md) 创建、绑定或启动。保留警告，待启动任务不得进入依赖活动状态的步骤。
