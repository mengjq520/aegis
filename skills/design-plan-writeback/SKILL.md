---
name: design-plan-writeback
description: 回填指定设计快照并核验同一 Markdown 附件。
disable-model-invocation: true
---

# 设计回填

按 [写入契约](references/contract.md) 核对任务与冻结的正文。字段和附件分别按 [动作回执](../dev-hub-task-handoff/references/gates.md) 执行 before 和 after。

1. writeback 先查现有字段。相同则复用，不同且非空时核实覆盖语义。只更新方案字段，重新读取全文并核对摘要。
2. 字段确认后执行 upload。下载同名附件比对，缺少相符快照才运行 `python3 scripts/upload_markdown_attachment.py --project-dir <项目根> --task-number <设计任务号> --file <定稿绝对路径> --receipt <上传前回执.json>`。
3. 回查归属、文件名、文件 ID 与下载内容摘要。返回两项独立证据。字段成功而附件未确认报 PARTIAL。
