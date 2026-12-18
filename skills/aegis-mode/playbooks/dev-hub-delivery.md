### Dev Hub delivery（交付）

**你负责交付。核实成果、完成交接、验证结果。**

1. 应用 **principle-scope-first**，核实任务与实际成果。开发任务恢复关联需求与有效设计中的验收依据，用 **deslop** 审查变更，按 **principle-prove-it-works** 核实最终改动的实际行为；失败先排查观测，再按 **principle-fix-root-causes** 调查，按原验收依据复验。开发任务进入 REL-03 时，通过 Skill 工具调用 `document-delivery`，由其调用 `git-commit` 完成本地提交。不得自行拼接提交命令或推送。平台关闭失败与 Git 提交分别裁决。
2. 设计任务核对既有回填、关闭、工时和开发建单回执；缺失时按 **Dev Hub design** 的 [收尾参考](../references/dev-hub-closeout.md) 恢复获授权的动作，不重复写入，不执行编码或测试。
3. 按 **principle-verify-around-writes** 核实交付结果；REL-03 到本地提交核验为止。其他阶段只有项目约定要求时才运行 **Opening a PR** 与 **Babysit**。

**回复：** 实际交付成果、字段回读、任务状态与提交证据；未完成项及其原因。
