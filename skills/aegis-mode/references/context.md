# 任务上下文与执行约束

节点授权取当前任务范围、当前指令及宿主权限的交集，显式限定优先。本参考按事实或写入疑点使用，不是入口的固定前置步骤。仅在技能缺失、来源争议或审计明确要求时记录技能路径和摘要。交付物仍须核对实际 SHA-256。

首次确认任务或任务、版本、范围发生变化时简报锚点。缺项先查权威来源，只有故事时以故事号定位。后续只报新增结果、警告和阻塞，区分阶段产物与平台回执。

## 原则

应用前读对应叶子。

- **Authority Order**（principle-authority-order）缺字段或来源冲突时裁决。
- **Design Depth**（principle-design-depth）选择后继设计类型时确定深度。
- **Ground Before Act**（principle-ground-before-act）采信任务、版本、文件前核实。
- **One Source**（principle-one-source）恢复需求或设计时确定有效来源。
- **Verify Around Writes**（principle-verify-around-writes）写入和节点放行前后核验。

## 执行

主会话先读取 MCP input schema。使用 get_task_info(task_number=...)、get_story_info(story_num=...)。可以用 dev-cli mcp <tool> -h 确认参数，选定一种传输，未知结果先回查。缺少有效上游定稿时按需使用 [artifact-recovery](../../artifact-recovery/SKILL.md)。业务证据标 [已核实]、[推断] 或 [未知]。

所有平台动作、版本操作、文件写入和提交均在主会话执行。本地源码调查和反证可委派给原生 `Explore`，附锚点、疑点和证据路径，仅返回证据位置、反例和缺口。平台查询由主会话补齐。无法确认只读权限或缺少原生能力时，由主会话自行核查，不改派可写代理。

平台动作按所属 Skill 的 [动作回执契约](../../dev-hub-task-handoff/references/gates.md) 核验。每项写入前执行 `python3 "<安装根>/skills/dev-hub-task-handoff/scripts/check_gate.py" before <动作> <回执.json>`，回读后以 after 重跑。非零退出停止依赖步骤，只有 [交接回执](../../dev-hub-task-handoff/references/receipt.md) 明确列出的平台拒绝可凭独立核验走警告分支。未执行不得报告通过。每次操作重新核对目标，保留成功部分和具体阻塞。
