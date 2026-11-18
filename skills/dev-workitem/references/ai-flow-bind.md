# 建单后绑定 AI 工作流

回查通过的任务立刻绑定。不另问。绑定失败不撤任务，把脚本 JSON 写入交付结果。

在本 skill 目录执行，每个任务一次：

```bash
python3 scripts/bind_ai_flow.py \
  --project-dir "<项目根>" \
  --product-no "<产品编号>" \
  --task-no "<任务编号>" \
  --task-type <106|102|103|2> \
  --task-name "<任务名称>"
```

`--task-name` 用于开发类任务的标题判定：标题命中 `漏洞` / `安全修复` / `安全漏洞` / `CVE-` / `脆弱性` / `风险修复` / `安全扫描` 时绑定安全流程，否则回落普通开发流程。设计类、需求类任务不参与标题判定，只按任务类型映射。缺 `--task-name` 时退回纯类型映射。

`--project-dir` 是业务项目根（含 `.mcp.json` 或 `.claude/.mcp.json`）。有 `.dev-cli/workflow-bind-rules.json` 时只认其中 `matchOrder` 的 `taskTypeNames`，不使用该文件的 fallback。没有该文件时用内置对应（安全流程也在内置规则里，不依赖该文件）：

| 任务类型 | task_type | flowCode |
| --- | --- | --- |
| 概要设计、详细设计 | 102、103 | `tpl-1793936397720` |
| 开发、编码、程序开发 | 2 | `tpl-1793931909149` |
| 开发（标题命中安全关键词） | 2 | `tpl-1794392598900`（安全流程，内置；产品模板清单没有该模板时回落普通开发流程） |
| 架构设计 | 106 | 不绑定 |

脚本调用 `bind_ai_flow`：`entityType=TASK`，`bizNos` 为任务编号，`productNo` 为产品编号，`flowCode` 为上表模板编码。

内置安全流程命中后，脚本先用 `get_flow_template_list` 确认该产品有 `tpl-1794392598900`：没有则回落普通开发流程并在输出 `note` 中写明；清单读取失败时视为未知，仍按安全流程尝试绑定。项目自带规则文件时不做这项检查。

`ok=false` 且 `failure_code=FLOW_UNMATCHED` 时停止该任务的绑定并说明原因。绑定失败不改用其他模板重试。
