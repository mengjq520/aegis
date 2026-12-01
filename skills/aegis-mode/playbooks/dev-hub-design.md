---
### Dev Hub design

**You own the design and the gate. Recover, design, write back.**

Dev Hub 正式设计任务进入方案设计时，按业务任务／需求关联恢复有效上游产物，不把一次运行编号当成产物归属边界。先调用 `get_task_info(task_number=<当前任务编号>)` 核实当前任务及其关联需求和技术产品编号，再调用 `get_story_info(story_num=<需求编号>)` 读取权威需求；以 `get_task_list(req_num=<需求编号>, tproduct_id=<技术产品编号>, page_num=<页码>, page_size=60)` 查询关联任务，不传 `types` 过滤以免漏掉其他类型任务的前序产物。

由第 1 页开始逐页读取：响应提供总页数／总条数时读完对应末页；未提供时持续请求下一页，直到返回记录少于 60 条（恰好 60 条时继续取下一页，空页表示结束）。

合并并按任务编号去重，再调用 `get_task_info(task_number=<候选任务编号>)` 核实候选关联。随后只在这些已核实任务对应的运行记录、附件和项目交付产物中定位 `requirements.md`、`technical-design.md` 等文件，不凭运行编号后缀、标题相似度或路径相似度认定归属。

设计范围以当前任务类型、目标版本和权威需求为准；其他版本的已交付成果可作为设计依据，须核实其在目标版本的适用性，并记录必要的适配与验证。

逐一核对当前及候选来源与权威需求的编号、范围、验收条件和目标版本；检查文件可读、非空、无占位内容且状态已定稿。与权威需求矛盾的当前 `requirements.md` 必须标记为无效并排除，不得继续作为设计上下文；无效设计也不得进入写回正文。对其余来源按定稿／有效状态及是否被后续有效版本取代排序，自动采用最近的有效版本，不因时间较新而采用无效产物。将恢复结果整理成唯一的 `recovery_manifest`，至少记录当前运行、目标 Dev Hub 任务、关联需求、被排除的无效产物、采用的来源任务／运行、`requirements.md` 与 `technical-design.md` 的绝对路径、目标版本、有效性依据及文件 SHA-256。设计与回填写入只能消费该清单指定的有效需求与设计正文。

若有多个候选，优先选同一交付链中最近且有效、未被后续有效版本取代的产物；不得要求用户在可判定的候选间选择。只有查询资料不完整、找不到可读取的有效产物，或候选在需求范围、验收条件、目标版本等关键事实上实质冲突且权威资料无法裁定时，才以明确证据阻塞，不继续设计或回填。

方案完成并定稿后、离开方案设计阶段前，必须调用 `../../design-plan-writeback/SKILL.md`，传入当前 Dev Hub 任务编号及 `recovery_manifest`。若方案产物在前序运行已定稿，直接以清单指定文件的同一正文快照回填并上传，不要求重复设计；若本次运行完成了新设计，则先将其登记为清单中最新的定稿来源。该交接只允许用同一正文快照更新“设计方案”字段并作为附件上传。只有字段回读与附件回查都通过后，才可继续后续阶段；任一阻塞时暂停，并保留本地设计成果与任务证据。

设计回填为 `READY` 后、离开本阶段前，按 [`../references/development-task-handoff.md`](../references/development-task-handoff.md) 为当前概要设计（102）、详细设计（103）或架构设计（106）任务建立或复用一笔关联开发任务并启动。任务启动状态回读确认后，才交给 REL-03 完成当前设计任务。此步骤只创建并启动后续工作项，不执行 AI 编码或代码测试；设计成果仍可进行需求符合性、方案一致性与文档完整性检查。

Order of work:

1. Print the anchor line. Apply **principle-scope-first** to every node. Design-only scope marks implementation, PR and babysit steps not applicable.
2. Recover upstream artifacts per the rules above. Apply **principle-ground-before-act**, **principle-exclude-invalid** and **principle-one-source**. Produce one `recovery_manifest`.
3. Trace the affected subsystem as in **Investigation**. Run `architect` when ownership, layering or a function boundary changes. Run **arena** when several shapes are valid, and **interrogate** when the design is contested. Drafts enter the manifest only once finalized.
4. Subagents here are read-only. Only the lead calls `design-plan-writeback` and performs development-task handoff writes.
5. Retries re-check before writing, per **principle-make-operations-idempotent**. The same body snapshot never uploads twice.
6. Exit only when `design-plan-writeback` returned `READY`, both the field read-back and attachment check passed, and the linked development task is confirmed active. Any block pauses under **principle-block-only-when-blocked**, with local design work and task evidence kept.

**Reply:** the manifest (excluded artifacts, adopted source, SHA-256), the design, the write-back evidence, the linked development task and active-state read-back, labeled `[已核实]`, `[推断]` or `[未知]`.
---
