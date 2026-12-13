**输入** 来源任务、定稿摘要、活动与历史工时，按需附设计回填回执和后继草稿。
**输出** 关闭、工时及覆盖全部目标的一份 task-handoff.json。
**授权范围** 只执行指定的关闭、工时、建单、绑定或启动动作。单项请求不补做其他写入。
**完成条件** 所选动作已回读，跨节点交接还须通过 check_handoff.py --release。警告独立保留。

1. 单独启动已核实的待启动任务时直接执行第 4 步的 start 及其回读。其余按 `../../document-delivery/SKILL.md` 核对任务、定稿和工时。104 复核已有 requirement 回执，缺失时执行 gate before/after requirement。设计须有字段及附件 READY。先查已有记录，完成态不再关闭。
2. 跨日先补历史差额。每次登记执行 gate before/after workload，关闭执行 gate before/after close。finish_task 同时记账，回读后仅补已确认的正差额。仅严格匹配拒绝或设计前置未完成可按回执契约另报工时并带警告继续。其余失败停止依赖步骤。
3. 需要后继时，按 ../references/sources.md 选一种设计类型，或接收 dev-task 的逐项草稿。按 `../../dev-hub-task-handoff/SKILL.md` 生成整批回执并执行 check_handoff.py 建单前检查。逐页查重，唯一匹配复用，作废保留历史，冲突阻塞。
4. 分别执行 gate before/after create、bind、start。创建后先回读身份和字段，再绑定已核实模板，仅待启动才启动。只有建单时才执行 create，绑定和启动各自需要授权。已有相符结果只走 reused 的 after 复核。严禁并发创建或盲目重试。
5. 回读实际状态，逐项交接业务任务号和来源摘要，齐备后对整批执行 check_handoff.py --release。待启动警告不得进入依赖活动状态的工作。单独启动既有任务只核实身份、待启动状态及启动回读。
