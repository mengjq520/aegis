---
name: principle-scope-first
description: "Apply before running any Dev Hub flow node, to decide whether it applies to this task."
disable-model-invocation: true
---

# Scope First

每个节点执行前，以当前指令或节点显式约束（如工作流 `data.other`）、任务详情的类型与范围、项目约定确定本节点的授权边界。超出授权边界的节点或 playbook 后续步骤标记为不适用并停止越界动作，不把选择交给用户，也不虚报已执行或自动扩展任务（例如纯设计任务的 DEV-03 编码实施，或限定只做分析不流转的节点中的任务关闭与建单）。宿主不支持标记不适用时，保留成果与阻塞证据，报告流程限制，不把该节点伪装为已完成。任务范围无法从权威资料判定时，继续独立工作并说明缺失证据。

aegis 的 playbook 默认覆盖完整阶段；当前节点或任务范围只授权其中一部分时，其余步骤一律按本原则收束。