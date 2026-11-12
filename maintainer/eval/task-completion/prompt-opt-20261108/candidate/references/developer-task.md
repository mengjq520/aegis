# 关联开发任务配置

仅在 `follow_up=development` 时读取。参数以包内 `scripts/create_task.py --help` 为准：

| 参数 | 资料来源与约束 |
| --- | --- |
| `--task-name` | 用户确认的开发任务名称 |
| `--product-no` | 父设计任务产品编号 |
| `--project-no` | 父任务列表回读的项目编号 |
| `--priority` | 明确的紧急／高／中／低 |
| `--task-type 2` | 本 Skill 只建立开发任务 |
| `--assignee` | 平台真实处理人域账号 |
| `--pre-task` | 当前父设计任务编号 |
| `--story-num` | 来源需求编号，需求来源时必填 |
| `--estimate-hours` | 开发预估工时，不得使用设计实际工时代填 |
| `--version-no` | 已确认的修改版本 |
| `--estimate-finish` | 已确认的完成日期时间 |
| `--review --reviewer` | 要求审核时提供实际审核人员 |

缺少必要资料在完成父任务之前阻断。建立或复用后回读，不自动启动任务。
