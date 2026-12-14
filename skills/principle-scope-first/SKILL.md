---
name: principle-scope-first
description: "Apply before running any Dev Hub flow node, to decide whether it applies to this task."
disable-model-invocation: true
---

# Scope First

每个节点执行前，以当前任务详情的类型、范围和项目约定判断节点是否适用。节点要求超出当前任务范围时，自行按任务范围处理，不把选择交给用户。不适用的节点记录任务类型、范围和跳过原因，标记为不适用并继续，不虚报已执行，也不自动扩展当前任务（例如纯设计任务的 DEV-03 编码实施）。宿主不支持标记不适用时，保留成果与阻塞证据，报告流程限制，不把该节点伪装为已完成。任务范围无法从权威资料判定时，继续独立工作并说明缺失证据。

aegis 的 Feature 等 playbook 默认包含实现、PR、babysit。范围只含设计时，这些步骤一律按本原则处理。