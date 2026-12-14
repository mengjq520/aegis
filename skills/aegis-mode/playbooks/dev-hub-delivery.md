### Dev Hub delivery

**何时用：** REL-03 交付节点。

**You own the hand-off. Deliver, read back, commit.**

开发任务在 REL-03 调用 `../../document-delivery/SKILL.md` 回填交付字段、完成任务并调用 `../../git-commit/SKILL.md`。设计任务在方案设计阶段已按 **Dev Hub design** 完成方案回填、关闭、工时登记核验与 MCP 开发建单；REL-03 核对这些回执，缺失时返回设计流程恢复，不能重复关闭或记账。

步骤：

1. 打印锚点行。应用 **principle-scope-first**. 设计任务没有编码或 PR 步骤。
2. 开发任务：在 `document-delivery` 之前运行 **deslop** 技能。`document-delivery` 在交付字段与实际变更范围核实后调用 `git-commit`。Dev Hub 任务关闭失败单独报告，本身不跳过已授权的代码提交。
3. 设计任务：核对设计阶段的完成、工时与开发建单回执。已完成的不重复关闭或登记；缺失的按 Dev Hub design 的顺序恢复：回写、关闭、核验／登记工时、MCP create_task。
4. 只有项目约定要求时才运行 Opening a PR 与 Babysit。
5. 退出条件：交付字段已回读，并标注 `[已核实]`。

**回复：** 交付字段回读结果、提交或任务完成结果，并标注证据。
