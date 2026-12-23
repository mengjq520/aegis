# 设计阶段收尾：回写、启动、关闭、工时、建单

仅在实际设计交接或恢复交接时使用。工时规则见 `../../document-delivery/references/workload.md`，开发任务字段见 `../../dev-hub-task-handoff/references/task-fields.md`。

## 顺序

1. **启动设计任务。** `get_task_info` 核实状态：待启动调 `start_task` 并回读，进行中继续，其他状态报告阻塞。
2. **方案回写。** 定稿后、离开方案设计阶段前调用 `../../design-plan-writeback/SKILL.md`，传入任务编号与 `recovery_manifest`。前序运行已定稿的方案，用清单指定文件的同一正文快照回填，不重复设计；本次新设计先登记为清单中最新的定稿来源。字段回读与附件回查都通过才继续，否则暂停并保留本地成果与任务证据。
3. **关闭与工时。** `READY` 后立即调用 `../../document-delivery/SKILL.md` 的设计分支，不等编码、测试或 REL-03。
4. **建单。** 按设计的模块、改动点、依赖顺序与验收要求整理开发任务名称与明细，资料不足先补设计，不建笼统任务。把任务草稿、`technical-design.md` 路径与 SHA-256、`recovery_manifest` 和收尾回执交给 `../../dev-hub-task-handoff/SKILL.md`，创建 `task_type=2` 的任务。建单前与放行前校验见下方「门禁校验器」，后续节点从同一 `task-handoff.json` 读取业务任务编号。

## 门禁校验器

平台写入与阶段放行前运行对应校验器，退出码非 0 不写入、不放行。

- `scripts/gate/check_manifest.py` 校验 `recovery_manifest`，方案回写前加 `--require-design`。
- `scripts/gate/check_evidence.py <正文文件> --for-write --evidence <当前证据清单> --output .aegis/gate-receipts/<任务编号>/evidence-result.json` 校验正文与独立证据清单的表达形式与本地文件存在性，并输出 READY 回执供 Dev Hub 写入门禁核验；清单至少包含一条实际核实的依据，正文不必嵌入证据标签。
- `scripts/gate/check_fields.py` 在建单后校验任务字段、提效方式与模板绑定。
- `skills/dev-hub-task-handoff/scripts/check_handoff.py <task-handoff.json> --output .aegis/gate-receipts/<来源任务编号>/before-create-result.json` 在建单前校验来源回执并输出 READY 回执供 `create_task` 门禁核验，创建并启动后加 `--release` 校验放行，回执契约见 `../../dev-hub-task-handoff/references/receipt.md`。

校验器只验证数据一致，不证明输入为真。所有证据定位必须指向当前真实的工具回执。

## 受阻时继续

关闭因严格匹配或未完成前置任务被拒，且设计回填与正数工时均已回读时，阶段返回 `CONTINUE_WITH_WARNINGS`，仍继续建单。开发任务若仍被前置条件阻止启动，保留待启动并记录 `PREDECESSOR_NOT_COMPLETED`，不伪报启动。其他失败原因不适用。

## 恢复

附件已存在且摘要一致则复用，仍继续核验工时与建单。任何一步失败都保留已成功部分，恢复时从实际状态继续。REL-03 只回查设计回填、工时、建单、提效方式与模板结果，不重复登记。设计阶段不执行 AI 编码或代码测试。
