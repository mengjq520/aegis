# 整批交接回执

同一来源任务只维护一份 task-handoff.json。每个动作指向通过 [动作门禁](../../aegis-mode/references/gates.md) 的完整 JSON，包含原始预期、证据引用与实际回读。引用统一用绝对路径 ref 和原始字节 sha256。不能用检查器输出、READY 字符串或手填的任务状态替代。旧版单目标回执仅用于定位，先查现状再补证，禁止为生成回执重做平台写入。

以下是 104 转设计的建单前结构。占位值必须替换。

```json
{
  "source": {"number":"T1","type":104,"status":2,"story_number":"S1","product_no":"P","version":"v1"},
  "document": {"path":"/run/requirements.md","sha256":"定稿摘要"},
  "design_reason":"模块边界已定，需要确定方法与异常处理",
  "actions": {
    "requirement":{"ref":"/run/requirement.json","sha256":"动作摘要"},
    "close":{"ref":"/run/close.json","sha256":"动作摘要"}
  },
  "targets":[{"type":103,"name":"设计目标","description":"理由、范围与验收明细"}]
}
```

- 104 只派生一个 102、103 或 106。选择依据见 [来源契约](../../aegis-mode/references/sources.md)。设计转开发时，document 改为 technical-design.md，去掉 design_reason 和 requirement，actions 加入 design、writeback、upload、dev-task，保留 close。把已归档 drafts 的每项 change、name、description 原样复制到 targets，类型均为 2。
- close 回读须含 product_no、状态及当日工时。跨日时顶层 history 列出每个历史日期对应的 workload 动作引用。同一日只保留最后核平的累计结果。
- 执行 `python3 scripts/check_handoff.py <task-handoff.json>`。核实整批草稿和来源后逐项查重，每次建单前重核当前批次和实际入参。只处理未完成项。

每个目标回读后在该项内补齐以下值。create 以来源为 task，bind 和 start 以目标为 task。bind 回读含 product_no 和 flowCode。context_handoff 指向下游实际收到的上下文 JSON，含 task、story、version、sha256（来源文档摘要）、status。

```json
{
  "number":"T2","status":1,
  "actions":{
    "create":{"ref":"/run/T2-create.json","sha256":"动作摘要"},
    "bind":{"ref":"/run/T2-bind.json","sha256":"动作摘要"},
    "start":{"ref":"/run/T2-start.json","sha256":"动作摘要"}
  },
  "context_handoff":{"ref":"/run/T2-input.json","sha256":"输入摘要"}
}
```

执行 `python3 scripts/check_handoff.py <task-handoff.json> --release`。逐个复核原动作、建单字段与提效、绑定模板、启动状态及上下文，整批业务号唯一且覆盖全部草稿才可交接。退出 2 代表 BLOCKED，已成功项保留。退出 0 时仍须区分 READY 和 CONTINUE_WITH_WARNINGS。两次检查均可加 --output 保存结果。脚本不调用平台，宿主需要按退出码与状态控制下游。

## 明确拒绝

仅严格匹配不受支持（STRICT_MATCH_UNSUPPORTED），或设计因前置未完成（PREDECESSOR_NOT_COMPLETED）被拒绝关闭，才可记录顶层 completion_error。保留 close 原动作，回读需含相同 error、真实状态 1 和 product_no，另附 actions.workload 核平同日同范围工时。未确认结果不得映射成拒绝。

仅上述情形下，启动又被前置未完成明确拒绝时，目标项记录 start_error 为 PREDECESSOR_NOT_COMPLETED，start 回读附同值 error 和真实状态 0。保留待启动任务，禁止按已启动执行。拒绝动作只复核写前门禁、拒绝证据与当前状态，不能记作成功。恢复后重新查询，再更新受影响的引用。
