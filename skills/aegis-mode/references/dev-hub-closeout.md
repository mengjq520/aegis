# 设计阶段收尾：回写、启动、关闭、工时、建单

由 **Dev Hub design** 第 4 步使用。工时规则见 `../../document-delivery/references/workload.md`，开发任务字段见 `../../dev-hub-task-handoff/references/task-fields.md`。

## 顺序

1. **启动设计任务。** `get_task_info` 核实状态：待启动调 `start_task` 并回读，进行中继续，其他状态报告阻塞。
2. **方案回写。** 定稿后、离开方案设计阶段前调用 `../../design-plan-writeback/SKILL.md`，传入任务编号与 `recovery_manifest`。前序运行已定稿的方案，用清单指定文件的同一正文快照回填，不重复设计；本次新设计先登记为清单中最新的定稿来源。字段回读与附件回查都通过才继续，否则暂停并保留本地成果与任务证据。
3. **关闭与工时。** `READY` 后立即调用 `../../document-delivery/SKILL.md` 的设计分支，不等编码、测试或 REL-03。
4. **建单。** 按设计的模块、改动点、依赖顺序与验收要求整理开发任务名称与明细，资料不足先补设计，不建笼统任务。把任务草稿、`technical-design.md` 路径与 SHA-256、`recovery_manifest` 和收尾回执交给 `../../dev-hub-task-handoff/SKILL.md`，创建 `task_type=2` 的任务。建单前及放行前校验见其 `references/receipt.md`，后续节点从同一 `task-handoff.json` 读取业务任务编号。

## 受阻时继续

关闭因严格匹配或未完成前置任务被拒，且设计回填与正数工时均已回读时，阶段返回 `CONTINUE_WITH_WARNINGS`，仍继续建单。开发任务若仍被前置条件阻止启动，保留待启动并记录 `PREDECESSOR_NOT_COMPLETED`，不伪报启动。其他失败原因不适用。

## 恢复

附件已存在且摘要一致则复用，仍继续核验工时与建单。任何一步失败都保留已成功部分，恢复时从实际状态继续。REL-03 只回查设计回填、工时、建单、提效方式与模板结果，不重复登记。设计阶段不执行 AI 编码或代码测试。
