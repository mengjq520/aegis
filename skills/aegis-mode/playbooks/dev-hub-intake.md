### Dev Hub intake（需求接入）

**你负责这道门禁。先理解需求，再选择并启动设计任务。**

1. 按 **principle-scope-first** 核对当前指令与节点约束（如工作流 `data.other`）。调用 `../../requirement-intake/SKILL.md` 核验并启动当前流程任务。调用方给出了当前任务就核验并沿用，不要求它是类型 104，也不另建；没有才查找可复用的 104。恢复已完成任务时直接核验身份与定稿成果，继续收尾回查。
2. 分析需求：
   - 检查需求详情的 `files[]` 与 `description`／`design_note` 中的 `<img`；存在附件或图片时按 `../references/dev-hub-attachments.md` 的对应脚本核对当次清单与复用，不重复加载已读指引或已核实内容。
   - 原始证据读完后，读取 `../references/dev-hub-evidence.md`，先提炼业务期望及实质疑点，再按疑点自主补证、开展适用的独立反证并裁决。代码取证以目标版本为准；只读节点不切换分支。
3. **检查阻塞性缺口并形成需求文档。** 依据第 2 步的业务结论和证据裁定处理未决事项；新发现的实质疑点按第 2 步补证，证据变化按证据指引重新裁决。
   - 业务分析、适用反证及裁决完成后，才读取 `../../requirement-intake/references/requirements-template.md` 并首次写入 `requirements.md`；已在上下文中则到此时再使用。校验脚本也仅在形成文档后按需读取。第 10 章记录有效证据、目标版本提交及实际核对范围；仍会改变设计范围或验收结果的未决事实及查核结果写入第 12 章，标为“待确认（阻塞）”。
   - 运行 `check_requirements.py`，退出码判定与阶段出口规则见 `../references/dev-hub-intake-gates.md` 的「需求文档校验退出码」与「完成条件」。
4. 按 **principle-scope-first** 判定仅分析、不流转时，在完成需求证据裁定、校验及归档后按 `../references/dev-hub-intake-gates.md` 的「完成条件」收束，后续步骤不适用。否则调用 `../../version-baseline/SKILL.md` 取得目标版本基线；若第 10 章已核验的提交与交接基线不同，先核对相关证据差异。基线阻塞只阻止依赖该基线的设计执行，不回头撤销已确认的结果；报告下一阶段阻塞。
5. 按 `../references/dev-hub-intake-gates.md` 的「设计任务类型选择」选定一种设计类型，整理选择理由、任务名称、目标、范围与验收明细。
6. 调用 `../../document-delivery/SKILL.md`，按任务详情回读的实际类型选分支（需求分析 104 走需求分析分支），传入需求文档路径、摘要和完成活动证据。自行核算工时并关闭当前任务，回读任务状态与工时；已登记工时只核验或补差，不询问用户。document-delivery 返回 `READY`，或返回严格匹配拒绝分支的 `CONTINUE_WITH_WARNINGS` 后进入下一步。后者按 dev-hub-task-handoff 的继续分支处理：关闭未成功单独记录，继续核验／补报工时、建单、尝试启动和编号交接。
7. 调用 `../../dev-hub-task-handoff/SKILL.md`，传入来源任务、关闭与工时回执、需求文件路径／摘要、目标设计类型及任务草稿。通过 MCP `create_task` 创建设计任务，再调用 `start_task` 并回读。恢复时核对既有任务，已作废任务由该 Skill 按替代建单规则处理。
8. 向后续阶段传递新设计任务编号、类型、来源任务编号、需求文件路径与摘要。方案设计、写回及附件使用新设计任务编号。流程运行编号仅用于归档，不作为业务任务编号。阶段放行与回报要求见 `../references/dev-hub-intake-gates.md` 的「完成条件」。

**回复：** 按 `../references/dev-hub-intake-gates.md`「完成条件」对应分支回报需求文档路径与摘要、证据裁决及平台交接回执。
