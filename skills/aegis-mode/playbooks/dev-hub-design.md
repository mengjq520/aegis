### Dev Hub design（方案设计）

**何时用：** 对需求阶段已建立并启动的概要设计（102）、详细设计（103）或架构设计（106）任务。当前任务仍是需求分析（104）时，先回 **Dev Hub intake**。

**你负责设计和门禁。恢复、设计、回写、交接。**

1. 打印锚点行。按 **principle-scope-first** 确定本节点授权。只做设计时，实现、PR 和 babysit 标记为不适用。
2. 按 `../references/dev-hub-recovery.md` 恢复上游产物。应用 **principle-ground-before-act** 与 **principle-authority-order**，产出唯一的 `recovery_manifest`，运行 `python3 ../../../scripts/gate/check_manifest.py <manifest>`，退出码 0 才继续。
3. 按 **Investigation** 追踪受影响的子系统。所有权、层次或函数边界变化时跑 `architect`，多个形状都成立时跑 **arena**，设计有争议时跑 **interrogate**。再写 `technical-design.md`：起草或修订 `technical-design.md` 前，调用 `../../design-spec/SKILL.md`，按 `get_task_info` 回读的设计类型（概要 102、详细 103、架构 106）读取对应的公司设计模板，严格按其章节标题、编号、顺序与表头输出，不增删、改名。定稿前运行该 Skill 的 `scripts/check_design.py`：退出码 1 按输出逐条修正再重跑；退出码 3 表示待确认表有“待确认（阻塞）”，按阻塞处理，不回填、不建单；退出码 0 才算定稿，记录绝对路径和 SHA-256。模板落地前已定稿的既有 `technical-design.md` 不因未通过该校验而被判无效，只有本次新写或修订的正文须通过。
4. 此处的子代理只读。只有主导会话依次调用 `design-plan-writeback`、`document-delivery`、`dev-hub-task-handoff`。按 `../references/dev-hub-closeout.md` 完成方案回写、启动设计任务、关闭、工时登记和开发任务建单。写入前后遵循 **principle-verify-around-writes**。
5. 重试前先复查再写，同一正文快照不重复上传（**principle-make-operations-idempotent**）。
6. 退出条件：`design-plan-writeback` 返回 `READY`，字段回读与附件回查都通过，工时已核验且无重复登记。正常情况下设计任务已确认关闭、新建的开发任务已启动。因前置任务未完成而被拒绝关闭时，只有在独立登记并回读了正数的活动工时之后，才允许 `CONTINUE_WITH_WARNINGS`，继续创建开发任务、绑定规定的提效方式与执行模板，平台仍阻止启动时保留待启动状态和实际的拒绝原因。其他未核实的状态，在保留本地设计成果与任务证据的前提下暂停（见路由的 Dev Hub 写入一节）。

**Reply:** the manifest (excluded artifacts, adopted source, SHA-256), the design, the write-back evidence, the MCP `create_task` result and active-state read-back for the development task, labeled `[已核实]`, `[推断]` or `[未知]`.
