---
### Dev Hub intake

**You own the gate. Read-only understanding, then start the task.**

先选定任务型 Playbook，再判断工作是否属于 Dev Hub 正式交付。调查、咨询、原型及其他没有 Dev Hub 工作项的Playbook 不触发此路由。正式交付流程（包括流程节点明确要求需求理解、需求编号或关联任务的情形）必须在离开需求理解阶段前调用 `../../requirement-intake/SKILL.md`，传入需求资料、执行意图，以及流程提供的当前任务编号（如有）。

`requirement-intake` 优先核验并启动流程当前任务；没有当前任务时才按契约查找或建立需求分析任务。只有收到 `STARTED`并取得任务详情回读，才能继续正式交付的下一个阶段。`BLOCKED` 时保留任务编号与证据并暂停；不得以`requirements.md` 已产出代替任务启动。`UNDERSTOOD` 仅适用于非 Dev Hub 咨询路径。目标版本与仓库基线仍由`version-baseline` 单独处理。

完成正式 Dev Hub 需求理解并确认后续需基于目标版本仓库开展设计／开发时，立即调用`../../version-baseline/SKILL.md` 准备基线，并按其结果继续或处理阻塞。

Order of work:

1. Print the anchor line. Fetch missing fields per **principle-authority-order**.
2. Work as in **Investigation**: read only what this step needs.
3. Run `requirement-intake` and `version-baseline` in the lead, never in a subagent.
4. Exit only when `requirement-intake` returned `STARTED` and the task detail was read back, and, if design or development needs the target version, `version-baseline` was handled. Label each with `[已核实]` and its read-back.

**Reply:** the anchor line, the intake result, the version baseline result, each with `[已核实]` evidence, and any `[推断]` or `[未知]` that remains with its effect.
---