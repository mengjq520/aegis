---
name: dev-hub-task-handoff
description: 校验平台交接回执并创建、绑定或启动指定后继任务。
disable-model-invocation: true
---

# dev-hub-task-handoff

按 [交接回执](references/receipt.md) 运行 `python3 scripts/check_handoff.py <task-handoff.json>`。建单、绑定、启动分别执行 `python3 scripts/check_gate.py before <动作> <回执.json>`，回读后以 `after` 复核。交接回读后加 `--release` 再验。非零退出不放行。

调用前按需读取 [参数与结果契约](references/contract.md)。脚本路径相对本技能目录。
