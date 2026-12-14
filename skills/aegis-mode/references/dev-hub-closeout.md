# 设计阶段收尾：回写、启动、关闭、工时、建单

由 **Dev Hub design** 第 4 步使用。工时核算见 `../../document-delivery/references/workload.md`，开发任务字段见 `../../dev-hub-task-handoff/references/task-fields.md`。

## 方案回写

方案完成并定稿后、离开方案设计阶段前，必须调用 `../../design-plan-writeback/SKILL.md`，传入当前 Dev Hub 任务编号及 `recovery_manifest`。若方案产物在前序运行已定稿，直接以清单指定文件的同一正文快照回填并上传，不要求重复设计；若本次运行完成了新设计，则先将其登记为清单中最新的定稿来源。该交接只允许用同一正文快照更新“设计方案”字段并作为附件上传。只有字段回读与附件回查都通过后，才可继续后续阶段；任一阻塞时暂停，并保留本地设计成果与任务证据。

## 启动设计任务

进入设计实施前，用 `get_task_info` 核实设计任务状态：待启动时调用 MCP `start_task` 并回读，已进行中则继续，其他不可执行状态报告阻塞。

## 关闭、工时与开发任务

`technical-design.md` 定稿并经 `design-plan-writeback` 返回 `READY` 后，按其中的模块、改动点、依赖顺序与验收要求整理开发任务名称与明细；资料不足时补齐设计，不创建笼统任务。随后立即调用 `../../document-delivery/SKILL.md` 的设计分支，优先完成设计任务关闭与自行核算的工时登记并回读，不等待后续编码、测试或 REL-03 节点。`finish_task` 会同时写入工时，关闭后回查工时，仅补报未登记差额，不重复登记，也不询问用户小时数。若平台因前置任务未完成而拒绝关闭，则核实设计方案字段和 `technical-design.md` 附件均已回填，单独登记并回读依据设计活动估算的正数工时，返回 `CONTINUE_WITH_WARNINGS` 和 `PREDECESSOR_NOT_COMPLETED`，仍继续创建开发任务；不得填 0、重复登记或伪报设计任务已完成。

设计收尾为 `READY`，或因严格匹配／前置任务门槛受阻但设计回填与正数工时均已回读的 `CONTINUE_WITH_WARNINGS` 后，将任务草稿、`technical-design.md` 路径及 SHA-256、`recovery_manifest` 和设计收尾回执交给 `../../dev-hub-task-handoff/SKILL.md`，调用 MCP `create_task(task_type=2, ...)` 创建并绑定开发任务。通常启动并回读；若前置任务门槛仍阻止启动，保留任务为待启动并记录 `PREDECESSOR_NOT_COMPLETED`，不得伪报启动成功。任务描述必须承接定稿技术方案的拆解。附件已存在且摘要一致时复用附件，仍继续核验工时和建单；任何一步失败都保留已成功部分，恢复时从实际状态继续。后续 REL-03 只回查设计回填、工时、建单、效率方式及模板结果，不重复登记。设计阶段不执行 AI 编码或代码测试。

依 `dev-hub-task-handoff/references/receipt.md` 执行建单前及放行前校验；关闭被严格匹配拒绝时记录警告，继续工时与开发建单。后续节点从同一 task-handoff.json 读取业务任务编号。

## 受阻时的继续分支

关闭因严格匹配或未完成前置任务而受阻时，按对应的已核实继续分支处理：先确认设计回填及工时证据，再创建由设计修改点拆分的开发任务，绑定规定的提效方式与执行模板，尝试启动并回读状态；关闭或启动未成功均如实保留，阶段报告 `CONTINUE_WITH_WARNINGS`。其他失败原因不适用此分支。