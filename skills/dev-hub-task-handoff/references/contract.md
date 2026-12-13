# 后继任务

允许的任务转换：

| 来源任务 | 目标任务 | 依据来源 |
| --- | --- | --- |
| 需求分析（104） | 概要设计（102）、详细设计（103）或架构设计（106） | 定稿 `requirements.md` |
| 概要设计（102）、详细设计（103）、架构设计（106） | 开发（2） | `recovery_manifest` 指定的定稿 `technical-design.md` |

由调用方传入已定稿的目标名称和明细，104 来源附设计类型选择理由。按需求与技术产品取全分页再逐一查详情。唯一复用键包括需求、产品、前置任务、类型和具体变更点，核对完整明细。作废状态 3 仅作历史。重复、同一变更点明细冲突或创建结果未知时先回查，不直接新建。

create_task 传 task_type、task_source=需求、product_no、story_num、pre_task_number、task_name、task_description、assignee_id、priority_name。处理人与优先级继承来源，缺失才取需求。优先级 1 至 4 依次为紧急、高、中、低。只提交已确认的附加字段。提效、评审与模板常量用 `python3 "<安装根>/skills/dev-hub-task-handoff/scripts/check_gate.py" defaults <类型>` 读取，template 仅供匹配。创建后核对身份、明细、处理人和优先级，设计另核对评审设置和提效，开发通过列表回查提效代码。

按当前产品 get_flow_template_list 精确匹配唯一模板及 taskTypes，使用真实 flowCode 调 bind_ai_flow(entityType="TASK", bizNos=目标任务号, productNo=产品编号, flowCode=模板编码)。先查既有绑定，一致则复用。执行列表不可用时保留绑定回执和读取限制，不重复绑定、不声称已回读。仅状态 0 启动，1 或 4 直接复核。
