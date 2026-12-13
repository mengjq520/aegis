# 任务上下文与执行约束

节点授权取清单头部与当前指令的交集，显式限定优先。仅在技能缺失、来源争议或审计明确要求时记录技能路径和摘要。交付物仍须核对实际 SHA-256。

首次确认任务或任务、版本、范围发生变化时简报锚点。缺项先查权威来源，只有故事时以故事号定位。后续只报新增结果、警告和阻塞，区分阶段产物与平台回执。

## 原则

应用前读对应叶子。

- **Authority Order**（principle-authority-order）缺字段或来源冲突时裁决。
- **Ground Before Act**（principle-ground-before-act）采信任务、版本、文件前核实。
- **One Source**（principle-one-source）恢复需求或设计时确定有效来源。
- **Verify Around Writes**（principle-verify-around-writes）写入和节点放行前后核验。

## 执行

主会话先读取 MCP input schema。使用 get_task_info(task_number=...)、get_story_info(story_num=...)。可以用 dev-cli mcp <tool> -h 确认参数，选定一种传输，未知结果先回查。按需读取同目录的 `sources.md`。业务证据标 [已核实]、[推断] 或 [未知]。

按主路由的委派边界执行。需求分析、设计、回填和交接期间对业务代码只读。实施阶段可委派授权范围内的代码修改。平台操作、版本切换及交付始终留在主会话。

首次使用门禁读同目录 `gates.md`。写前及回读后执行对应校验，非零则停止依赖动作。只有 handoff 规定的明确平台拒绝可走警告分支。
