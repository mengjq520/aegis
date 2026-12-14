---
name: document-delivery
description: >
  完成 Dev Hub 需求分析、设计和开发阶段的任务收尾。开发任务在 REL-03 回填交付信息、核验平台收尾结果后调用既有 git-commit；
  需求分析任务在 requirements.md 定稿后、设计任务在方案回填后完成当前任务并核验工时。按阶段产物定稿时机调用；开发任务在 REL-03 收尾。
disable-model-invocation: true
---

# document-delivery — 阶段任务收尾

先用 `get_task_info` 读取任务，只选一个分支执行。任务类型以平台返回为准，不以节点名、运行标题或对话猜测替代；无法识别时回报 `TASK_NOT_CONFIRMED`。

| 分支 | 前置条件 | 收尾 |
| --- | --- | --- |
| 开发 | 实际改动满足当前任务验收，验证证据与待交付版本一致，交付信息可核实 | 回填交付字段并回读，完成开发任务并回读，调用 `git-commit` |
| 需求分析（104） | `requirements.md` 定稿，范围与验收核验通过 | 完成任务并核验工时 |
| 设计 | `design-plan-writeback` 返回 `READY` | 完成任务并回读 |

## 核验任务

核对任务编号、产品编号（以详情回读的 `tproduct_id` 为准，调用方给出的必须一致）、类型、状态与操作权限。缺失或不一致回报 `TASK_NOT_CONFIRMED`。此后所有操作限定在这一个任务。

## 开发分支

1. **整理交付资料。** 按 [上游产物恢复](../aegis-mode/references/dev-hub-recovery.md#开发阶段复用) 核对适用验收依据及当前代码基线、预期提交范围和真实自测证据。需要同步代码时在验证之前完成；版本或相关改动发生变化后复验受影响行为。若本次获授权提交，先精确暂存并核对拟提交树与真实验证对象一致，记录 HEAD 和 `git write-tree`，后续回填、关闭及提交均使用这一组证据；未授权提交时不为取得摘要而暂存。已发现的验收失败未解决、验收证据不足或无法确认验证对象时，不关闭任务，不把未执行检查记为通过。根因调查沿用原生 **principle-fix-root-causes**；不为通过验证而改写验收。从实际变更、执行记录与已确认信息形成：`modified_file`、`edit_description`、`suggestion`（测试建议）、`integrate_attention`（无则写“无”）、`self_test_desc`（未执行的检查不得写成已通过）、`efficiency_type_name`（取字典中与实际一致的值）、`real_workload`（见 `references/workload.md`）。产品配置要求的其他字段（兼容性说明、开关／菜单配置、表结构变更等）从权威配置与交付证据取值，无法确认回报 `PRODUCT_FIELDS_UNKNOWN`，不以空值绕过。
2. **回填。** `update_task_info(task_nums, append_update=false, ...)` 覆盖写入，随后 `get_task_info` 逐字段回读。结果未知先回读，确认未写入前不重发；仍不确定回报 `WRITE_RESULT_UNKNOWN`。
3. **完成任务。** 回读通过且必填齐全后调用一次 `finish_develop_task`，参数与第 2 步冻结的资料一致：`task_nums`、`tproduct_id`、`real_workload`、`description`、`efficiency_type_name`、`modified_file`、`edit_description`、`suggestion`、`integrate_attention`、`self_test_desc` 及产品必填项。不另调工时接口。调用前按平台已核实的允许状态判断；调用后以平台实际状态转换契约和任务回读确认完成。明确拒绝记 `TASK_COMPLETION_FAILED`，状态含义或结果未知记 `WRITE_RESULT_UNKNOWN`，不以猜测的状态名判成功或失败，不改用 `finish_task`。结果未知先回读，不重复调用。
4. **提交代码。** 平台关闭失败不阻止提交，见 `references/verdicts.md`。仅当用户明确授权提交或已批准的外部节点明确授权提交时调用 `../git-commit/SKILL.md`，以实际授权作 `authorization_source`，传入任务编号、变更信息和说明线索。缺少授权则保留已完成的平台结果并报告提交未授权，不伪造授权来源。`git-commit` 负责分支检查、精确暂存、公司模板与核实；传递已验证的基线、改动范围和自测证据，不在提交阶段隐式拉取或改变已验证内容。本 Skill 不替代它，也不推送。仅当提交含需人工确定版本的受控源文件且规则无法推导时版本才构成阻塞，派生的 `deploy.xml` 版本不阻止提交。提交未确认则整体为 `PARTIAL` 并附 `COMMIT_NOT_CONFIRMED`。平台与 Git 状态分别报告。

## 需求分析与设计分支

1. **核验成果。**
   - 104：读取 `requirements_path`，确认非空、已定稿、编号／范围／验收一致，SHA-256 等于 `requirements_sha256`；不要求设计回填。
   - 设计：`design_writeback_result` 必须为 `READY`（涵盖字段回填与 Markdown 附件回查），且“设计方案”字段回读包含定稿方案。否则回报 `DESIGN_WRITEBACK_NOT_READY`，不重复回填，不完成任务。
2. **完成任务。** 任务已完成则跳到第 3 步。否则按 `references/workload.md` 核算本日未登记的正数工时，调用 `finish_task(task_nums, tproduct_id, real_workload, description)`，不传 `suggestion`（避免覆盖设计方案），随后 `get_task_info` 回读。结果未知先回读，不重复调用。
3. **核验工时。** `finish_task` 已写入 `real_workload`，不得整笔重填。回查工时明细与日期，仅在确认有未登记差额时 `submit_task_workload` 补差并回查。已有入账无法核实时保留关闭状态并报告 `PARTIAL`，不假定为零。关闭与工时均回读确认返回 `READY`。

## 判定

关闭被拒绝时的继续条件、状态码与结果判定见 `references/verdicts.md`。回报任务编号与类型、字段回读结果、完成状态；开发再报提交号与文件，设计再报回填／附件证据。

## 门禁

回填前对内容运行 `python3 <repo>/scripts/gate/check_evidence.py <内容文件> --for-write --evidence <当前证据清单>`，非零退出不写入。建单前后的校验见 `dev-hub-task-handoff`。
