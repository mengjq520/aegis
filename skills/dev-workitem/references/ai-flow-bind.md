# 建单后绑定 AI 工作流

回查通过的任务立刻绑定。不另问。绑定失败不撤任务，把脚本 JSON 写入交付结果。

在本 skill 目录执行，每个任务一次：

```bash
python3 scripts/bind_ai_flow.py \
  --project-dir "<项目根>" \
  --product-no "<产品编号>" \
  --task-no "<任务编号>" \
  --task-type <106|102|103|2>
```

`--project-dir` 是业务项目根（含 `.mcp.json` 或 `.claude/.mcp.json`）。有 `.dev-cli/workflow-bind-rules.json` 时只认其中 `matchOrder` 的 `taskTypeNames`，不使用该文件的 fallback。没有该文件时用内置对应：

| 任务类型 | task_type | flowCode |
| --- | --- | --- |
| 概要设计、详细设计 | 102、103 | `tpl-1793936397720` |
| 开发、编码、程序开发 | 2 | `tpl-1793931909149` |
| 架构设计 | 106 | 不绑定 |

脚本调用 `bind_ai_flow`：`entityType=TASK`，`bizNos` 为任务编号，`productNo` 为产品编号，`flowCode` 为上表模板编码。

`ok=false` 且 `failure_code=FLOW_UNMATCHED` 时停止该任务的绑定并说明原因。绑定失败不改用其他模板重试。
