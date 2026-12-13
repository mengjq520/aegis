**输入** 来源任务及所选动作需要的定稿、工时或后继草稿。
**输出** 各动作回执及每个后继的 task-handoff.json。
**授权范围** 只执行指定的关闭、工时、建单、绑定或启动。
**完成条件** 所选动作已回读。跨节点交接须通过 check_handoff.py --release。

1. 单独绑定或启动既有任务直接到第 4 步。104 按 [清单格式](../../dev-hub-task-handoff/references/gates.md#清单) 登记需求定稿，执行 gate before requirement，通过后才可收尾或建单。设计须字段和附件均 READY。
2. 按需执行 [任务收尾](../../document-delivery/SKILL.md)。仅 [交接回执](../../dev-hub-task-handoff/references/receipt.md) 允许的拒绝可带警告继续。无后继动作即结束。
3. 104 核对 [基线](../../version-baseline/SKILL.md)，按 [设计深度](../../principle-design-depth/SKILL.md) 将选型理由、目标、范围及验收边界写入描述。设计转开发使用 [逐项草稿](dev-task.md)。
4. 调用 [后继任务](../../dev-hub-task-handoff/SKILL.md)。保留警告，待启动任务不得进入依赖活动状态的步骤。
