# 交接回执与校验

本契约只拥有阶段之间的平台证据与放行结果。需求分类在 intake，技术方案拆解在 design，完成与工时在 document-delivery；这里不复制业务步骤。

主 Agent 从当前工具回读整理临时过程文件 `.aegis/gate-receipts/<来源任务编号>/task-handoff.json`（仅放在被 `.gitignore` 忽略的 `.aegis/gate-receipts/` 运行缓存目录下，不写入业务代码或交付物目录；`--release` 通过后自动清理）。字段形状：

```json
{
  "source": {"number": "T-source", "type": 104, "status": 2, "story_number": "S", "product_no": "P"},
  "target": {"type": 103, "name": "设计目标", "description": "范围与验收明细"},
  "document": {"path": "/absolute/requirements.md", "sha256": "实际摘要"},
  "workload": {
    "basis": "activity_estimate",
    "activities": [{"description": "需求澄清与验收整理", "hours": 1.5}],
    "registered_hours": 1.5
  },
  "evidence": {
    "source_readback": "当前 get_task_info 回执路径或记录定位",
    "workload_readback": "当前工时明细回执路径或记录定位"
  }
}
```

- `basis` 只接受 `activity_estimate` 或 `measured_active_time`；预估任务工时只作对照，不能直接当活动工时。`registered_hours` 是当前阶段范围内已入账合计，不是整单所有历史投入。
- 设计转开发使用来源类型 102/103/106、目标类型 2、`technical-design.md`，并补 `evidence.design_writeback="READY"`。
- 关闭接口拒绝严格匹配时继续工时与建单，写 `evidence.completion_error="STRICT_MATCH_UNSUPPORTED"`。来源设计因前置任务未完成而被拒绝关闭时，只有字段和附件均 READY、正数工时已单独登记并回读、任务身份与来源摘要一致，才可继续建单并写 `evidence.completion_error="PREDECESSOR_NOT_COMPLETED"`。其他拒绝、未知结果或工时不确定不得映射到这两个分支。由平台受支持路径完成并重新回读成功后，才可移除此错误；保留原失败回执供追溯。
- 所有 evidence 定位必须指向当前真实工具回执，不得用 Agent 自述替代。校验器验证数据一致性，不自行证明输入真实性，也不调用 API。

建单前执行：

```sh
python3 <skill-dir>/scripts/check_handoff.py .aegis/gate-receipts/<来源任务编号>/task-handoff.json --output .aegis/gate-receipts/<来源任务编号>/before-create-result.json
```

退出码 0（READY 或 CONTINUE_WITH_WARNINGS）继续调用 `create_task`。创建、启动回读后补齐 `target.number/status/pre_task_number/story_number/product_no` 与 `evidence.target_readback`。下一节点确认接收新业务编号后，写入 `evidence.context_handoff` 的真实输入记录定位，再执行（校验通过后脚本自动删除临时的 `task-handoff.json`，保留含 `source_task_number` 与 `target_task_number` 的 `release-result.json` 回执）：

```sh
python3 <skill-dir>/scripts/check_handoff.py .aegis/gate-receipts/<来源任务编号>/task-handoff.json --release --output .aegis/gate-receipts/<来源任务编号>/release-result.json
```

退出码 2 表示 `BLOCKED`，禁止把阶段报告为 READY 或放行下游。文档、关闭、工时、创建、启动分别保留成功证据；重新回读实际状态后恢复。相同回执重复校验没有平台副作用。

服务端权限、原子去重和跨会话并发隔离由实际平台提供；本地回执校验不能证明这些能力。未验证时不得报告原子建单或服务端授权已经保障。

宿主必须在调用建单工具之前和节点放行之前执行这两项检查；仅在 Markdown 写下命令不能强制约束宿主。当前仓库不包含外部流程引擎源码，部署时需要将退出码检查接入实际节点执行器。未接入前只能报告“本地校验已通过”，不能报告宿主门禁已生效。

来源关闭因严格匹配或设计任务的前置任务未完成而被拒绝时，仅在规定的身份、设计回填、来源摘要及正数工时证据齐备后，校验器返回 CONTINUE_WITH_WARNINGS、退出码 0。后续仍尝试 start_task；若平台明确拒绝启动，记录 evidence.start_error="PREDECESSOR_NOT_COMPLETED"，回读实际待启动状态并保留任务。不能用这些分支处理身份未知、其他接口错误或工时不一致，不能把警告解释为任务关闭／启动成功。
