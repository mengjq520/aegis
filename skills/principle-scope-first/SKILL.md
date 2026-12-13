---
name: principle-scope-first
description: "Apply before selecting capabilities or running any flow node; establish the current task scope and authorized completion conditions."
disable-model-invocation: true
---

# Scope First

以当前任务目标、权威任务详情、明确的执行范围、授权及完成条件选择适用的 Principle、Skill 和 Playbook，不以调用来源、任务编号或历史流程推定额外授权。

已有工作流明确当前执行节点及输入输出时，仅完成该节点，不重复编排、提前执行后继节点或扩大写入范围。已有任务编号不等于授权启动、关闭、登记工时或建单。只读分析不得进行平台写入；源码调查不需要工作区对齐时，优先获取目标版本只读证据。复用已核验输入，按实际业务任务编号查询，不以数字 task_id 代替 task_number。

完整交付属于当前任务范围时，自主执行适用 Playbook 的完整交付及授权写入；无需用户另选执行模式。仅需求分析时直接使用 requirement-analysis，其他限定范围的任务同样选择对应能力。节点产物、业务就绪、版本基线及平台交接分别判断，不能以未获授权的后继动作作为本节点的完成条件。

范围不适用的步骤不执行。例如设计任务不执行 DEV-03 编码；按宿主支持的方式记录不适用或返回当前节点结果，不擅自推进未授权的后继节点。缺少关键证据时继续独立工作，只暂停实际依赖缺口的动作；不虚报完成。Feature 等 Playbook 的实现、PR、babysit 同样受当前范围约束。
