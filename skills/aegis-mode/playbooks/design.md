**何时使用** 已有需求定稿，要为 102、103 或 106 任务编写或修订设计说明书。
**输入** 102、103 或 106 任务、目标版本、需求定稿。
**输出** technical-design.md 和更新后的 recovery_manifest。
**授权范围** 只读调查和本地设计；启动、回填、建单均须独立授权。
**完成条件** 每项需求有可定位、可验证的设计响应，关键问题已解决，定稿摘要一致。

1. 核实任务类型与有效需求。
   1. 缺定稿：按需用 [定稿恢复](../../artifact-recovery/SKILL.md)。
   2. 任务待启动且获启动授权：用 [后继任务](../../dev-hub-task-handoff/SKILL.md) 启动。
2. 按 [动作回执](../../dev-hub-task-handoff/references/gates.md) 核验 before design。
3. 核实 [目标基线](../../version-baseline/SKILL.md)。缺失时暂停依赖基线的分析。
4. 按需求编号追踪调用链、接口、数据与配置，记录仓库、版本、路径、类或方法及行号。
   1. 按疑点查 Knowledge、SVN、图谱或实际运行库的 Database MCP。
   2. 跨边界设计用 [architect](../../architect/SKILL.md)。
5. 从现状与验收目标的差距确定改动、依据、保留范围、依赖和验证断言。关键冲突先补证。
6. 按影响核对异常恢复、事务、并发、幂等、共享状态清理、性能、安全、兼容和部署。
7. 结论确定后用 [设计说明书](../../design-spec/SKILL.md) 编写并校验；有效历史定稿可复用。
8. 按 [权威顺序](../../principle-authority-order/SKILL.md) 登记定稿，按动作回执核验 after design。格式通过不代表业务正确。
