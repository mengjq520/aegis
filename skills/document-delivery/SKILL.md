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
| 开发 | 修改与自测完成，交付信息可核实 | 回填交付字段并回读，完成开发任务并回读，调用 `git-commit` |
| 需求分析（104） | `requirements.md` 定稿，范围与验收核验通过 | 完成任务并核验工时 |
| 设计 | `design-plan-writeback` 返回 `READY` | 完成任务并回读 |

## 核验任务

核对任务编号、产品编号（以详情回读的 `tproduct_id` 为准，调用方给出的必须一致）、类型、状态与操作权限。缺失或不一致回报 `TASK_NOT_CONFIRMED`。此后所有操作限定在这一个任务。

## 开发分支

1. **整理交付资料。** 从实际变更、执行记录与已确认信息形成：`modified_file`、`edit_description`、`suggestion`（测试建议）、`integrate_attention`（无则写“无”）、`self_test_desc`（未执行的检查不得写成已通过）、`efficiency_type_name`（取字典中与实际一致的值）、`real_workload`（见 `references/workload.md`）。产品配置要求的其他字段（兼容性说明、开关／菜单配置、表结构变更等）从权威配置与交付证据取值，无法确认回报 `PRODUCT_FIELDS_UNKNOWN`，不以空值绕过。
2. **回填。** `update_task_info(task_nums, append_update=false, ...)` 覆盖写入，随后 `get_task_info` 逐字段回读。结果未知先回读，确认未写入前不重发；仍不确定回报 `WRITE_RESULT_UNKNOWN`。
3. **完成任务。** 回读通过且必填齐全后调用一次 `finish_develop_task`，参数与第 2 步冻结的资料一致：`task_nums`、`tproduct_id`、`real_workload`、`description`、`efficiency_type_name`、`modified_file`、`edit_description`、`suggestion`、`integrate_attention`、`self_test_desc` 及产品必填项。不另调工时接口。状态不是“审核不通过”“开发中”“测试不通过”时记 `TASK_COMPLETION_FAILED`，不改用 `finish_task`。结果未知先回读，不重复调用。
4. **提交代码。** 平台关闭失败不代表交付资料无效；身份、回读与变更范围已核实即继续。调用 `../git-commit/SKILL.md`，以当前用户的明确指令作 `authorization_source`，传入任务编号、变更信息和说明线索，无需再问是否提交。`git-commit` 负责分支检查、精确暂存、公司模板与核实；本 Skill 不替代它，也不推送。仅当提交含需人工确定版本的受控源文件且规则无法推导时版本才构成阻塞，派生的 `deploy.xml` 版本不阻止提交。提交未确认则整体为 `PARTIAL` 并附 `COMMIT_NOT_CONFIRMED`。平台与 Git 状态分别报告。

## 需求分析与设计分支

1. **核验成果。**
   - 104：读取 `requirements_path`，确认非空、已定稿、编号／范围／验收一致，SHA-256 等于 `requirements_sha256`；不要求设计回填。
   - 设计：`design_writeback_result` 必须为 `READY`（涵盖字段回填与 Markdown 附件回查），且“设计方案”字段回读包含定稿方案。否则回报 `DESIGN_WRITEBACK_NOT_READY`，不重复回填，不完成任务。
2. **完成任务。** 任务已完成则跳到第 3 步。否则按 `references/workload.md` 核算本日未登记的正数工时，调用 `finish_task(task_nums, tproduct_id, real_workload, description)`，不传 `suggestion`（避免覆盖设计方案），随后 `get_task_info` 回读。结果未知先回读，不重复调用。
3. **核验工时。** `finish_task` 已写入 `real_workload`，不得整笔重填。回查工时明细与日期，仅在确认有未登记差额时 `submit_task_workload` 补差并回查。已有入账无法核实时保留关闭状态并报告 `PARTIAL`，不假定为零。关闭与工时均回读确认返回 `READY`。

## 关闭被拒绝

`finish_task` 不支持启用设计开发严格匹配的产品，这是平台能力阻塞。遇到下列拒绝，保留任务未关闭与失败回执，不改用开发／测试完成接口，不关闭严格匹配配置，不把未验证的“只能界面处理”当作替代能力：

- 严格匹配拒绝：记 `STRICT_MATCH_UNSUPPORTED`。
- 设计任务因前置任务未完成被拒：先回读确认设计字段与 `technical-design.md` 附件已写回，再按 `references/workload.md` 单独登记工时并回查，记 `PREDECESSOR_NOT_COMPLETED`。

两者在工时已核验后返回 `CONTINUE_WITH_WARNINGS`，并传递 `completion_error` 与已验证的交付证据，由 design playbook 继续建单。其他拒绝、未知结果、回填缺失或工时不确定不走此分支，也不建单。

## 结果

- `READY`：所选分支的平台状态均已回读；开发另有 `git-commit` 回执与提交号。
- `PARTIAL`：有明确成功部分，提交或其他可分离步骤未确认。
- `BLOCKED`：身份、前置条件、必填资料或平台状态无法确认。

回报任务编号与类型、字段回读结果、完成状态；开发再报提交号与文件，设计再报回填／附件证据。调用回执、命令已执行、本地文件存在，单独都不算交付完成。

## 门禁

回填前对内容运行 `python3 <repo>/scripts/gate/check_evidence.py <内容文件> --for-write`，非零退出不写入。建单前后的校验见 `dev-hub-task-handoff`。
