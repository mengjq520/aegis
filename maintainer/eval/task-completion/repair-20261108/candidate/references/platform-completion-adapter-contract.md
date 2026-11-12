# 平台完成适配契约

接口字段来源是旧版脚本，不代表当前平台已联调。发布前通过授权 dev-hub 查询正式工具定义，并验证状态字段、工时事务语义和严格匹配完成能力。

| 能力 | 现有工具/脚本 | 约束 |
| --- | --- | --- |
| 任务回读 | get_task_info / get_task_list | task_number 精确选唯一结果，错误回应不能当任务 |
| 普通设计完成 | scripts/finish_task.py → finish_task | tproduct_id、task_nums、real_workload、description；不传 suggestion |
| 补记工时 | scripts/submit_workload.py → submit_task_workload | 仅在明确未入账、事务状态已核实后使用 |
| 创建开发任务 | scripts/create_task.py → create_task | 开发类型 2，pre_task_number 关联父任务；先查重 |
| 严格匹配完成 | 尚无已验证适配器 | 不猜工具名、参数或顺序；需要真实平台契约 |

普通模式：完成 → 状态与工时核验 → 按确认范围创建或复用开发任务 → 全量回读。
严格匹配：先确认正式事务能力和所需配置，再执行正式路径；无支持路径则 PLATFORM_ACTION_REQUIRED。不能因严格匹配报错就要求关闭开关，也不能认定先建开发任务必定可解决。

工时三态为已入账、明确未入账、未知。任务详情不提供明细时为未知；错误回应也不能证明没有副作用。非成功或超时先保留 pending，再核验，不自动重试。

脚本在运行目录 `.aegis/runs/task-completion/` 保存非 raw 回执。每次尝试拥有独立 attempt_id，进程锁防止同目录并发重复提交；该机制不是平台级幂等。

本候选未取得正式任务状态契约，提交前需提供绑定当前回读快照的核验证据；该 JSON 是本地适配输入，不是新增平台字段。恢复证据还须绑定 attempt_sha256。恢复仅确认 completed 或完整 not_applied，部分写入或未知结果不得转成可重试。

日期以执行机器当天校验，执行前核对机器与平台时区。finish_task 没有工作日期参数，历史工时不能用该接口冒充当日完成事务。

保留真实平台回应、调用参数和恢复历史；凭证不写入证据。所有最终成功均需要平台回读核验，且不以审批哈希作为本节点新增闸门。
