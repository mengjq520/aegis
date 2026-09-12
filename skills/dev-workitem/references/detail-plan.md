# 详情与计划模式

本 Skill 解决从 Dev 平台编号或现有任务事实出发，取得可信上下文并形成可执行计划的问题。
查询、规范化、澄清和分解是同一问题的连续环节，不拆成多个 Skill。

## 模式

- `detail`：查询或规范化详情，供需求核对、设计输入、路由等流程使用。
- `plan`：在详情基础上继续分解为可执行步骤。

## 执行

1. 校验 `task_id` 与 `task_detail` 至少有一个；两者都有时以 `task_detail` 为事实来源，避免重复查询。
2. 需要查询时，根据用户明确类型或编号选择 DevHub 工具：
   - 任务单：`get_task_info(task_number=<task_id>)`。
   - 需求单：`get_story_info(story_num=<task_id>)`，并调用
     `get_case_info_by_story_num` 补充关联用例。
   - 类型无法确定时询问用户，不猜测。
3. 规范化 `id`、`type`、`title`、`description`、`status`、`priority`、`owner`、
   `acceptance_criteria`、`dependencies`、`related_ids`、`cases` 和 `source`；缺失值标记
   `unknown`。
4. `detail` 模式直接返回规范化事实，不创建计划。
5. `plan` 模式提取当前行为、期望变化、范围、非目标、约束、依赖、验收条件和风险；验收条件编号为 `AC-1`…`AC-n`。拆成 3–8 个可独立执行且可验证的
   子任务。每项写明前置依赖、覆盖的 AC、完成定义和验证建议，粒度约 0.5–3 天。
   验收条件必须可观察（旁人能判对错），禁止只写正确/正常/完善/待定；Write Hook 会拦截笼统 AC。
   无独立验收条款时在计划中写明跳过原因，不得留空 AC 表。
6. 按 [task-plan.md](../template/task-plan.md) 返回结果；只有显式提供
   `output_path` 时才写文件。

## 独立调用

用户可以直接提供 DevHub 编号，也可以粘贴已有详情。不得为同一编号重复查询。需要状态流转时，本次只读模式完成后停止，由用户或 Workflow 重新以 `mode=workitem` 进入。
