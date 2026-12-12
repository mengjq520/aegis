### Dev Hub design

**You own the design and the gate. Recover, design, write back.**

只对由需求分析阶段建立并启动的概要设计（102）、详细设计（103）或架构设计（106）任务执行本 Playbook。进入方案设计时，按业务任务／需求关联恢复有效上游产物，不把一次运行编号当成产物归属边界。先调用 `get_task_info(task_number=<当前任务编号>)` 核实当前任务及其设计类型、关联需求和技术产品编号；再调用 `get_story_info(story_num=<需求编号>)` 读取权威需求；以 `get_task_list(req_num=<需求编号>, tproduct_id=<技术产品编号>, page_num=<页码>, page_size=60)` 查询关联任务，不传 `types` 过滤以免漏掉其他类型任务的前序产物。若当前任务仍是需求分析（104），不得在该任务上写回设计方案或建立开发任务；返回 Dev Hub intake 创建／启动适当的设计任务后再进入本流程。

由第 1 页开始逐页读取：响应提供总页数／总条数时读完对应末页；未提供时持续请求下一页，直到返回记录少于 60 条（恰好 60 条时继续取下一页，空页表示结束）。

合并并按任务编号去重，再调用 `get_task_info(task_number=<候选任务编号>)` 核实候选关联。随后只在这些已核实任务对应的运行记录、附件和项目交付产物中定位 `requirements.md`、`technical-design.md` 等文件，不凭运行编号后缀、标题相似度或路径相似度认定归属。

设计范围以当前任务类型、目标版本和权威需求为准；其他版本的已交付成果可作为设计依据，须核实其在目标版本的适用性，并记录必要的适配与验证。

逐一核对当前及候选来源与权威需求的编号、范围、验收条件和目标版本；检查文件可读、非空、无占位内容且状态已定稿。与权威需求矛盾的当前 `requirements.md` 必须标记为无效并排除，不得继续作为设计上下文；无效设计也不得进入写回正文。对其余来源按定稿／有效状态及是否被后续有效版本取代排序，自动采用最近的有效版本，不因时间较新而采用无效产物。将恢复结果整理成唯一的 `recovery_manifest`，至少记录当前运行、目标 Dev Hub 任务、关联需求、被排除的无效产物、采用的来源任务／运行、`requirements.md` 与 `technical-design.md` 的绝对路径、目标版本、有效性依据及文件 SHA-256。设计与回填写入只能消费该清单指定的有效需求与设计正文。

若有多个候选，优先选同一交付链中最近且有效、未被后续有效版本取代的产物；不得要求用户在可判定的候选间选择。只有查询资料不完整、找不到可读取的有效产物，或候选在需求范围、验收条件、目标版本等关键事实上实质冲突且权威资料无法裁定时，才以明确证据阻塞，不继续设计或回填。

## 设计分析先行（先于模板）

统一设计方案模板只约束最终交付的表达结构，不是设计思考的路线图。禁止先读取模板再逐章填充。完成以下分析后，才调用 design-spec 读取统一模板：

1. **确认需求基线。** 以 recovery_manifest 指定的有效 requirements.md 为唯一业务基线，提取需求编号、范围、业务规则、验收结果、约束和待确认事项；其他版本资料仅在核实适用性后作为依据。
2. **调查目标版本现状。** 以实际影响范围为边界，核查目标版本源码、入口与调用链、上下游依赖、数据结构/表字段、SQL、接口、配置及相关正式设计。按问题语义自主使用 Knowledge、SVN、Git 或其他权威来源，不固定查询顺序，不遍历无关资料。
3. **形成差距分析。** 对每项需求建立“需求编号 → 当前行为及证据 → 目标行为 → 差距/原因 → 设计决策 → 影响对象 → 验证点”链路。当前行为和代码对象必须有真实证据；注明目标版本、仓库路径、类/方法及行号。未定位的对象标记待确认，不猜造实现对象。
4. **识别变更边界。** 明确哪些对象新增、修改、删除、复用或保持不变；说明修改原因、调用影响、数据影响及兼容范围。业务模块名不等于代码修改对象，不把整个系统笼统列为改造范围。
5. **完成必要的技术推演。** 按实际影响分析接口契约、数据读写、事务/并发/幂等、异常与恢复、性能、安全、兼容性和部署约束。识别设计冲突及阻塞缺口；关键事实未确认时不得写成定案。
6. **自检设计闭环。** 确认需求有设计响应、决策有依据、修改对象可定位、影响范围清楚、验证点可执行。缺少证据时继续调查或明确阻塞，不以模板完整度代替设计完成度。

**文档成稿与格式校验。** 完成上述设计分析后，调用 `../../design-spec/SKILL.md`，统一使用 references/design-solution-template.md，不再按 102、103、106 加载不同模板。设计类型决定内容粒度：102 落到模块职责、核心流程与接口边界；103 落到模块、类、方法、配置和脚本；106 重点展开第 2、5、6、8 章。严格保留统一模板的章节标题、编号、顺序和表头；第 4、5、6、8 章不涉及时保留章节并说明依据。定稿前运行该 Skill 的 `scripts/check_design.py`：退出码 1 按输出逐条修正再重跑；退出码 3 表示第 1.2 节存在“仍阻塞”的上游待确认项，按阻塞处理，不回填、不建单；退出码 0 才算定稿，记录绝对路径和 SHA-256。模板落地前已定稿的既有 `technical-design.md` 不因未通过该校验而被判无效，只有本次新写或修订的正文须通过。

方案完成并定稿后、离开方案设计阶段前，必须调用 `../../design-plan-writeback/SKILL.md`，传入当前 Dev Hub 任务编号及 `recovery_manifest`。若方案产物在前序运行已定稿，直接以清单指定文件的同一正文快照回填并上传，不要求重复设计；若本次运行完成了新设计，则先将其登记为清单中最新的定稿来源。该交接只允许用同一正文快照更新“设计方案”字段并作为附件上传。只有字段回读与附件回查都通过后，才可继续后续阶段；任一阻塞时暂停，并保留本地设计成果与任务证据。

进入设计实施前，用 `get_task_info` 核实设计任务状态：待启动时调用 MCP `start_task` 并回读，已进行中则继续，其他不可执行状态报告阻塞。

`technical-design.md` 定稿并经 `design-plan-writeback` 返回 `READY` 后，按其中的模块、改动点、依赖顺序与验收要求整理开发任务名称与明细；资料不足时补齐设计，不创建笼统任务。随后立即调用 `../../document-delivery/SKILL.md` 的设计分支，优先完成设计任务关闭与自行核算的工时登记并回读，不等待后续编码、测试或 REL-03 节点。`finish_task` 会同时写入工时，关闭后回查工时，仅补报未登记差额，不重复登记，也不询问用户小时数。若平台因前置任务未完成而拒绝关闭，则核实设计方案字段和 `technical-design.md` 附件均已回填，单独登记并回读依据设计活动估算的正数工时，返回 `CONTINUE_WITH_WARNINGS` 和 `PREDECESSOR_NOT_COMPLETED`，仍继续创建开发任务；不得填 0、重复登记或伪报设计任务已完成。

设计收尾为 `READY`，或因严格匹配／前置任务门槛受阻但设计回填与正数工时均已回读的 `CONTINUE_WITH_WARNINGS` 后，将任务草稿、`technical-design.md` 路径及 SHA-256、`recovery_manifest` 和设计收尾回执交给 `../../dev-hub-task-handoff/SKILL.md`，调用 MCP `create_task(task_type=2, ...)` 创建并绑定开发任务。通常启动并回读；若前置任务门槛仍阻止启动，保留任务为待启动并记录 `PREDECESSOR_NOT_COMPLETED`，不得伪报启动成功。任务描述必须承接定稿技术方案的拆解。附件已存在且摘要一致时复用附件，仍继续核验工时和建单；任何一步失败都保留已成功部分，恢复时从实际状态继续。后续 REL-03 只回查设计回填、工时、建单、效率方式及模板结果，不重复登记。设计阶段不执行 AI 编码或代码测试。

依 `dev-hub-task-handoff/references/receipt.md` 执行建单前及放行前校验；关闭被严格匹配拒绝时记录警告，继续工时与开发建单。后续节点从同一 task-handoff.json 读取业务任务编号。

Order of work:

1. Print the anchor line. Apply **principle-scope-first** to every node. Design-only scope marks implementation, PR and babysit steps not applicable.
2. Recover upstream artifacts per the rules above. Apply **principle-ground-before-act**, **principle-exclude-invalid** and **principle-one-source**. Produce one `recovery_manifest`.
3. Trace the affected subsystem as in **Investigation** and complete the requirement-to-current-state-to-design-decision-to-change-object-to-verification chain before opening the template. Run `architect` when ownership, layering or a function boundary changes. Run **arena** when several shapes are genuinely valid, and **interrogate** when the design is contested; do not invoke them mechanically. Only then write `technical-design.md` from the single unified `design-spec` template, adapting detail depth to task type 102/103/106. A draft is finalized, and enters the manifest, only when content review is complete and `check_design.py` exits 0.
4. Subagents here are read-only. Only the lead calls `design-plan-writeback`, `document-delivery` and `dev-hub-task-handoff`, in that order.
5. Retries re-check before writing, per **principle-make-operations-idempotent**. The same body snapshot never uploads twice.
6. Exit when `design-plan-writeback` returned `READY`, both the field read-back and attachment check passed, and workload is verified without duplicate entries. Normally the design task must be confirmed closed and the created development task active. If `finish_task` is rejected because a predecessor is incomplete, allow `CONTINUE_WITH_WARNINGS` only after independently registering and reading back a positive activity-based workload; create the design-derived development tasks, bind the required efficiency method and execution template, and retain pending status plus the actual start rejection when the platform still blocks activation. Any other unverified state pauses under **principle-block-only-when-blocked**, with local design work and task evidence kept.

关闭因严格匹配或未完成前置任务而受阻时，按对应的已核实继续分支处理：先确认设计回填及工时证据，再创建由设计修改点拆分的开发任务，绑定规定的提效方式与执行模板，尝试启动并回读状态；关闭或启动未成功均如实保留，阶段报告 `CONTINUE_WITH_WARNINGS`。其他失败原因不适用此分支。

**Reply:** the manifest (excluded artifacts, adopted source, SHA-256), the design, the write-back evidence, the MCP `create_task` result and active-state read-back for the development task, labeled `[已核实]`, `[推断]` or `[未知]`.
