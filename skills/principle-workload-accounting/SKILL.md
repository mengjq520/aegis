---
name: principle-workload-accounting
description: "Apply before reporting Dev Hub work. Calculate this task's actual workload from its completed activities, net of existing entries, and read back what was registered."
disable-model-invocation: true
---

# Account for Workload

工时是任务已发生的事实，不是用户要补的表单。汇报 Dev Hub 工作前，按本任务已完成的活动自己核算。

- 有可核验的有效时间就用它。没有，就按活动类型和复杂度以 0.5 小时为单位估算，并在回报里标 `[推断]` 和依据。
- 先查该任务已有的工时记录，扣除重叠部分。
- 不因为用户没给工时就填 0。只提交为正数、尚未登记的实际投入，提交后回读。不重复登记，不虚增。
- 设计任务因前置任务未完成而无法关闭时，若设计字段和 `technical-design.md` 附件的回写已核实，且另行登记了为正数的工时，允许以 `CONTINUE_WITH_WARNINGS` 继续创建由设计派生的开发任务。不得声称设计任务已关闭。
