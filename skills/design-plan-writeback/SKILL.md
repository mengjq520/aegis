---
name: design-plan-writeback
description: 回填指定设计快照并核验同一 Markdown 附件。
disable-model-invocation: true
---

# design-plan-writeback

仅用于已定稿的设计。按 writeback 节点执行字段和附件两项门禁。附件上传运行 `python3 scripts/upload_markdown_attachment.py --project-dir <项目根> --task-number <设计任务号> --file <定稿绝对路径> --receipt <上传前回执.json>`。字段、附件分别返回摘要和回查结果。

调用前按需读取 [参数与结果契约](references/contract.md)。脚本路径相对本技能目录。
