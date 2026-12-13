**输入** REL-03 任务、既有交接回执、真实变更与自测证据。
**输出** 平台字段、状态、工时与独立的 Git 结果。
**授权范围** 设计任务只回查。开发任务按授权回填和完成，提交需明确授权，不推送。
**完成条件** 适用字段和状态已回读，授权提交已核实提交号，缺项报 PARTIAL 或 BLOCKED。

1. 设计任务只复核回填、关闭、工时和开发建单回执。缺失时定位恢复节点，禁止重复登记。
2. 开发任务运行 deslop，按 `../../../document-delivery/SKILL.md` 冻结实际交付字段。执行 gate before release，回填并逐项回读，执行 gate after release。
3. 核实允许的开发状态及工时。跨日只按 handoff 的 workload 门禁补登以前日期差额。执行 gate before/after finish，使用 finish_develop_task，禁止改用普通完成接口。结果未知先回查。
4. 身份、字段及变更范围已核实时，单独判断提交授权。授权且宿主允许才调用 `../../../git-commit/SKILL.md`。关闭失败单列，不掩盖 Git 结果。
