---
name: task-completion
type: skill
description: >
  核验已回填的设计方案，按平台正式能力完成设计任务、核对实际工时，
  并按确认范围创建或复用关联开发任务。触发：任务完成、填报工时并完成、完成设计任务。
version: 1.5.0
status: experimental
responsibility: 完成已回填设计任务并核对工时与关联开发任务
targets: [claude, cursor]
tier: extension
risk: medium
triggers: [task-completion, 任务完成, 填报工时并完成, 完成设计任务]
dependencies:
  mcp: [dev-hub]
  scripts: [scripts/finish_task.py, scripts/submit_workload.py, scripts/create_task.py]
inputs:
  - name: task_no
    required: true
    description: 设计任务编号，必须与平台回读一致
  - name: product_no
    required: false
    description: 默认使用回读产品编号；显式提供时须一致
  - name: work_date
    required: true
    description: yyyy-MM-dd；finish_task 只支持当日工时，不支持回填历史日期
  - name: actual_hours
    required: true
    description: 有限数字，严格大于 0 且不超过 24，设计任务实际工时
  - name: work_description
    required: true
    description: 实际工作说明
  - name: developer_tasks
    required: false
    description: 本次确认需要创建的关联开发任务配置；不需要时记录理由
outputs:
  - name: completion_result
    format: markdown
    description: 父任务状态、工时与开发任务的证据和差异
boundaries:
  - 完成、补记工时、创建开发任务分别仅运行本 Skill 对应脚本
  - 不重新设计，不回填方案，不上传附件，不擅自修改设计开发严格匹配开关
  - 不把未知工时当成未入账，不把请求成功当成最终验收通过
  - 开发任务完成不在本 Skill 范围
failure_codes:
  - code: BLOCKED
    meaning: 输入或前置核验证据缺失
  - code: MCP_UNAVAILABLE
    meaning: 平台不可达或认证缺失
  - code: PLATFORM_ACTION_REQUIRED
    meaning: 平台严格匹配拒绝且当前正式接口没有已验证的完成路径
  - code: UNKNOWN_OUTCOME
    meaning: 请求超时、内部错误或结果无法确认，禁止自动重试与补记
  - code: PARTIAL
    meaning: 已有操作成功，仍有必需结果未完成或未核验
gates: [user-confirm]
tags: [dev-hub, task, workload]
updated: 2026-11-08
---

# task-completion｜任务完成

平台适配与恢复见 [references/platform-completion-adapter-contract.md](references/platform-completion-adapter-contract.md)。工时字段见 [references/mcp-workload.md](references/mcp-workload.md)。交付前运行只读 [检查器](checks/task-completion-checker.md)。

本版本为隔离修复候选，状态 `PendingEvaluation`；不得以离线回归代替真实任务配对评测或平台验收。

## 1. 预检与完成路径

1. 查询当前设计任务，按 `task_number` 精确选唯一结果；核对产品、类型和方案。设计类型限定 102/103/106，接受整数或数字字符串；码与名称冲突时停止。
2. 方案须非空。标题和正文采用一致的 Unicode、大小写、标点正规化；文字命中只是主题线索。未命中时核验方案，不直接断言方案错误；允许以绑定当前回读快照的 `topic_verified: true` 证据继续。空标题、无方案或实际主题不同不能覆盖放行。
3. 不要求额外的 `APPROVED`、成果哈希、人工检查 PASS。其他节点已有审核要求仍由该节点负责。
4. 从正式平台工具契约确认完成状态字段、工时行为及严格匹配能力。不能根据错误信息猜测存在未公开参数。
5. **任务已完成：** 不再调用完成接口，转只读核验及尚未执行的后续操作。**任务进行中：** 根据平台能力进入下面分支。**状态未知：** `BLOCKED`，先核验状态。

### 普通模式

`finish_task.py` 完成任务 → 核验完成状态和工时 → 按本次确认范围创建或复用开发任务 → 全量回读。

### 严格匹配模式

先读取平台真实配置及正式完成接口定义，核实该路径是否支持开发任务配置及事务提交。若存在支持的操作，按真实定义及用户已确认参数执行；不得杜撰参数、盲目交换顺序或改平台开关。

当前 `finish_task.py` 只封装原 `finish_task` 字段，没有严格匹配事务适配器。已知开启且无支持的正式路径时，在写入前返回 `PLATFORM_ACTION_REQUIRED`，列出平台完成所需的已确认配置和具体阻断。不得报告完成。

若实际请求后收到严格匹配拒绝，保留平台原文与回执，核验是否产生工时或状态副作用。平台正式路径或条件改变后可以恢复；取消旧版「本会话永远不得再调用」规则。恢复须先解析回执，不能直接重试、补记工时或无依据地创建开发任务。

## 2. 完成脚本

从含有效 `.mcp.json` 的框架目录运行；业务仓也可使用 `.claude/skills/task-completion/` 路径。

```bash
python3 skills/task-completion/scripts/finish_task.py \
  --task-no "真实任务号" --work-date "yyyy-MM-dd" \
  --hours "4" --description "实际工作说明" --dry-run
```

可先执行 `finish_task.py --task-no "真实任务号" --inspect` 只读取得当前任务与 `snapshot_sha256`；不要求工时、日期、方案或主题文字先通过。此路径适用于主题未匹配、已完成任务及回执恢复取证。

预览只读取平台，不写回执或业务数据。输出当前任务及 `snapshot_sha256`。正式 `--yes` 之前，对当前快照核验平台状态；平台状态字段尚未联调，本候选不会猜状态码，使用本地核验证据 JSON：

```json
{
  "task_number": "真实任务号",
  "snapshot_sha256": "预览输出的当前快照哈希",
  "task_state": "in_progress",
  "topic_verified": true,
  "evidence": "真实平台查询结果或用户在官方界面明确核验的来源"
}
```

`task_state` 只能根据真实证据填 `in_progress` 或 `completed`。`topic_verified` 仅在方案经实际核验为同一主题时填 true，不得自动生成核验结论。证据不是另一道审核 Gate，已有平台查询或用户核验可直接复用；不得伪造来源。快照变动须重新核验。

用户已确认写入时，用相同参数将 `--dry-run` 改为 `--yes --verification-file <真实证据JSON路径>`。若已有确认不重复询问；缺工时、日期或工作说明时才索取。`--yes` 与 `--dry-run` 互斥。

`work_date` 必须是执行机器当天，提交前核对时区与平台工作日；当前完成接口没有日期参数，不能声称支持历史日期。`actual_hours` 不接受 0、负数、NaN 或无穷大。不得将开发预估工时用于设计实际工时。

传入字段仅 `tproduct_id`、`task_nums`、`real_workload`、`description`；不传 `suggestion`，保留已有方案与附件。exit 0 只代表调用成功或复用已有完成证据，不代表最终全量验收。

## 3. 防重与恢复

完成脚本以「平台端点 + 任务编号」锁定本地回执，目录为运行目录下 `.aegis/runs/task-completion/`，不写 raw trace。请求前持久化 pending；成功保存 succeeded。重复运行复用成功回执，不再调用完成接口。

此防重限于同一运行目录的本地回执。UI、旧脚本、其他机器完成的任务要以平台状态预检识别；不能宣称具备服务端幂等保证。生产使用前应联调正式状态字段和服务端幂等能力。

超时、内部错误、非成功业务码及未知回应均保留 pending，禁止自动重试或补记。恢复步骤：

1. 查询平台任务状态及本笔工时；缺明细时保持未知，不根据错误码推断没有副作用。
2. 重跑脚本只读取旧回执，取得 `attempt_sha256` 与当前 `snapshot_sha256`。
3. 在核验证据 JSON 加入 `previous_outcome`（`completed` 或 `not_applied`）、本次 `attempt_sha256` 及真实核验来源。只有明确完成或明确整笔请求未执行时才能选择对应结果；部分写入不能记 not_applied。
4. 同参数加 `--yes --verification-file <证据> --resolve-receipt completed` 或 `not_applied`。此操作只解析本地回执，不调用完成接口，并保留历史。
5. completed 后复用结果并继续核验；not_applied 后可在原阻断已消除且用户授权范围内重新预览及提交。结果仍未知或部分写入时维持 `UNKNOWN_OUTCOME/PARTIAL`，交由平台支持的修复路径，不删除回执绕过。

## 4. 工时核验与补记

将工时区分为三态：

| 状态 | 动作 |
| --- | --- |
| 已明确入账 | 记录完成接口或工时接口回覆及回读证据，继续下一步 |
| 已明确未入账 | 核实完成操作的状态与事务语义后，才允许补记 |
| 未知或查询不提供明细 | 不补记、不推断为 0；返回 PARTIAL 或 UNKNOWN_OUTCOME |

`get_task_info` 不含工时明细不能当成未入账。完成接口成功回覆可作写入证据；最终工时核验仍须平台明确的工时结果。`same_day_preflight: not_in_task_info` 只代表未知。

仅在证据确认需要补记时使用 `submit_workload.py`：先 `--dry-run`，再在授权范围内以相同参数 `--yes`，参数为 `--task-no --work-date --hours --progress 100 --description`。同日已有记录须核对；平台累加行为需用户明确同意才加 `--allow-same-day-sum`。完成请求结果未知时禁止借此补记。

## 5. 关联开发任务

只创建本次确认需要的任务；若不需要，记录理由，不为追求 SUCCESS 虚建任务。先查询已有任务，核对需求、名称、版本和前置设计任务；匹配则复用，歧义则停止。

使用 `create_task.py`，先 `--dry-run` 再在授权范围内 `--yes`。必填参数：`--task-name --product-no --project-no --priority --task-type 2 --assignee`。`--task-source` 为需求时 `--story-num` 必填；`--pre-task` 指向设计任务。开发预估工时用 `--estimate-hours`，版本用 `--version-no`，截止时间用 `--estimate-finish`，审核用 `--review --reviewer`。不得虚构处理人或配置。

普通模式仅在父任务完成及工时确认后进入本步。严格匹配模式采用已验证的正式事务路径，不能套用本顺序。创建失败保留先前成果并回报 PARTIAL，不自动删除任务。

## 6. 交付状态

- `SUCCESS`：父任务已完成、实际工时正确、必需开发任务与关联均有真实核验证据。
- `PARTIAL`：部分成功，仍有必需操作或核验未完成。
- `BLOCKED`：输入或前置证据不足，尚未提交。
- `PLATFORM_ACTION_REQUIRED`：平台严格匹配路径尚不支持，必须交由正式平台操作。
- `UNKNOWN_OUTCOME`：可能已有写入但结果不明，禁止重复写入。
- `FAILED`：有明确平台错误或数据不一致。

最终报告列出已完成项、未完成项、原始平台回覆、回执、工时证据与开发任务编号；不得把候选离线通过、接口返回成功或父任务单独完成报告为整个节点成功。
