# 设计阶段的上游产物恢复

由 **Dev Hub design** 第 2 步使用。适用对象是需求阶段建立并启动的 102／103／106 任务。有效性与取舍规则见 **principle-authority-order** 与 **principle-ground-before-act**，本文只写步骤。

1. `get_task_info(task_number)` 核实当前任务的设计类型、关联需求与技术产品编号。当前任务仍是 104 时，不在其上写回设计或建开发任务，回 Dev Hub intake 创建并启动设计任务。
2. `get_story_info(story_num)` 读权威需求。
3. `get_task_list(req_num, tproduct_id, page_size=60)` 不传 `types`，从第 1 页读到末页（有总数按总数；否则读到不足 60 条，恰好 60 条继续，空页结束）。按任务编号去重，逐个 `get_task_info` 核实关联。
4. 只在这些任务的运行记录、附件与交付产物里定位 `requirements.md`、`technical-design.md`。
5. 其他版本的已交付成果可作设计依据，须核实其在目标版本的适用性，并记录适配与验证。
6. 逐项核对当前及候选来源，排除无效者，选出最近有效版本，写入唯一的 `recovery_manifest`。清单字段：当前运行、目标任务、关联需求、被排除的产物、采用的来源任务／运行、两份文档的绝对路径、目标版本、有效性依据、SHA-256。
7. 运行 `scripts/gate/check_manifest.py`（写回阶段加 `--require-design`）。

仅在查询资料不完整、找不到可读的有效产物，或候选在关键事实上冲突且权威资料无法裁定时才阻塞。
