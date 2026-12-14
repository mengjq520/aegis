# 交接回执与校验

本契约只拥有阶段之间的平台证据与放行结果。设计类型选择见 [设计深度](../../aegis-mode/references/design-depth.md)，开发拆分见 [后继任务](../SKILL.md)，收尾见 [任务收尾](../../document-delivery/SKILL.md)；这里不复制业务步骤。

主 Agent 从当前工具回读整理 `task-handoff.json`，放在当前任务的产物目录。字段形状：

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
python3 <skill-dir>/scripts/check_handoff.py <task-handoff.json> --output <before-create-result.json>
```

退出码 0（READY 或 CONTINUE_WITH_WARNINGS）继续查重并执行 create 的字段和证据门禁。创建、启动回读后补齐 `target.number/status/pre_task_number/story_number/product_no` 与 `evidence.target_readback`。下一节点确认接收新业务编号后，写入 `evidence.context_handoff` 的真实输入记录定位，再执行：

```sh
python3 <skill-dir>/scripts/check_handoff.py <task-handoff.json> --release --output <release-result.json>
```

退出码 2 表示 `BLOCKED`，禁止把阶段报告为 READY 或放行下游。文档、关闭、工时、创建、启动分别保留成功证据；重新回读实际状态后恢复。相同回执重复校验没有平台副作用。

宿主必须在调用建单工具之前和节点放行之前执行这两项检查；仅在 Markdown 写下命令不能强制约束宿主。当前仓库不包含外部流程引擎源码，部署时需要将退出码检查接入实际节点执行器。未接入前只能报告“本地校验已通过”，不能报告宿主门禁已生效。

来源关闭因严格匹配或设计任务的前置任务未完成而被拒绝时，仅在规定的身份、设计回填、来源摘要及正数工时证据齐备后，校验器返回 CONTINUE_WITH_WARNINGS、退出码 0。后续仍尝试 start_task；若平台明确拒绝启动，记录 evidence.start_error="PREDECESSOR_NOT_COMPLETED"，回读实际待启动状态并保留任务。不能用这些分支处理身份未知、其他接口错误或工时不一致，不能把警告解释为任务关闭／启动成功。
