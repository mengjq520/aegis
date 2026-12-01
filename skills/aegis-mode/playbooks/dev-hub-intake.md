---
### Dev Hub intake

**You own the gate. Read-only understanding, then start the task.**

先选定任务型 Playbook，再判断工作是否属于 Dev Hub 正式交付。调查、咨询、原型及其他没有 Dev Hub 工作项的Playbook 不触发此路由。正式交付流程（包括流程节点明确要求需求理解、需求编号或关联任务的情形）必须在离开需求理解阶段前调用 `../../requirement-intake/SKILL.md`，传入需求资料、执行意图，以及流程提供的当前任务编号（如有）。

`requirement-intake` 优先核验并启动流程当前任务；没有当前任务时才按契约查找或建立需求分析任务。只有收到 `STARTED`并取得任务详情回读，才能继续正式交付的下一个阶段。`BLOCKED` 时保留任务编号与证据并暂停；不得以`requirements.md` 已产出代替任务启动。`UNDERSTOOD` 仅适用于非 Dev Hub 咨询路径。目标版本与仓库基线仍由`version-baseline` 单独处理。

仅当当前正式交付任务类型为需求分析（104）时，在需求分析成果定稿并通过需求范围、验收条件及文档完整性检查后，才于离开需求理解阶段前按 [`../references/development-task-handoff.md`](../references/development-task-handoff.md) 建立或复用一笔以前置任务关联当前需求分析任务的开发任务并启动。需要目标版本时，先完成 `version-baseline`。状态回读确认后才继续后续设计流程。此交接不执行 AI 编码或代码测试；只验证需求分析成果本身。其他当前流程任务仍按其实际类型路由，不在此处额外建单。

完成正式 Dev Hub 需求理解并确认后续需基于目标版本仓库开展设计／开发时，立即调用`../../version-baseline/SKILL.md` 准备基线，并按其结果继续或处理阻塞。

Order of work:

1. Print the anchor line. Fetch missing fields per **principle-authority-order**.
2. Work as in **Investigation**: read only what this step needs.
3. Run `requirement-intake` and `version-baseline` in the lead, never in a subagent.
4. Exit only when `requirement-intake` returned `STARTED` and the task detail was read back, and any required `version-baseline` is handled. If the current task is type 104, also require finalized requirement analysis and `development-task-handoff` `READY` with the linked development task active. Label each with `[已核实]` and its read-back.

**Reply:** the anchor line, intake and version-baseline results, the development-task handoff result, each with `[已核实]` evidence, and any `[推断]` or `[未知]` that remains with its effect.
---
