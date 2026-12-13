**输入** 102、103 或 106 任务、目标版本、需求定稿。
**输出** technical-design.md 和更新后的 recovery_manifest。
**授权范围** 只读调查和本地设计。
**完成条件** 每项需求有可定位、可验证的设计响应，关键问题已解决，定稿摘要一致。

1. 待启动且已获启动授权时先走 [交接](handoff.md)。执行 gate before design。核实 [目标基线](../../version-baseline/SKILL.md)，缺失时暂停依赖分析。
2. 按需求编号追踪调用链、接口、数据与配置，记录仓库、版本、路径、类或方法及行号。按疑点查 Knowledge、SVN 或实际运行库的 Database MCP。边界变化用 [architect](../../architect/SKILL.md)。
3. 从现状与验收目标的差距确定改动、依据、保留范围和验证断言。沿调用链按影响核对异常恢复、事务、并发、幂等、共享状态清理、性能、安全、兼容和部署。关键冲突先补证。
4. 结论确定后用 [设计说明书](../../design-spec/SKILL.md) 编写并校验。有效历史定稿可复用。按 [唯一来源](../../principle-one-source/SKILL.md) 登记定稿，执行 gate after design。
