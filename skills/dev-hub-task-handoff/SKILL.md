---
name: dev-hub-task-handoff
description: 按授权创建、绑定或启动任务，核验交接回执。
disable-model-invocation: true
---

# 后继任务

按 [平台契约](references/contract.md) 处理指定动作。create、bind、start 各自执行 [动作回执](references/gates.md) 的 before 和 after。单独启动既有任务时直接核实身份、待启动状态和启动回读。

1. 建单前，按 [交接回执](references/receipt.md) 为每个目标生成 task-handoff.json，运行 `python3 scripts/check_handoff.py <task-handoff.json>`。逐页查重，唯一匹配则复用，作废记录仅作历史，冲突时暂停。不并发建单。
2. 创建后回读身份和字段。需要绑定时核实唯一模板并回查绑定。需要启动时仅对待启动任务操作。已有相符结果直接复核。
3. 跨节点交接时回读实际状态，将业务任务号和来源摘要交给下一节点。取得接收证据后用 `--release` 复验。非零退出停止依赖动作，警告按回执契约保留原始拒绝及真实状态。
