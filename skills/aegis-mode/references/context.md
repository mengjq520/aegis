# 任务上下文与执行约束

继承基础工程原则。先读当前项目安装副本，记录实际调用的技能绝对路径与 SHA-256。缺少指定技能报 SKILL_NOT_INSTALLED。按主会话选定的清单执行。节点授权取头部与当前指令的交集，显式限定优先，历史记录不扩大授权。

首次和切换节点时输出 `锚点 任务 <编号> | 版本 <目标版本> | 阶段 <节点> | 范围 <任务范围> | 完成 <完成条件>`。缺项先查权威来源，只有故事时以故事号定位，取得任务号后更新。阶段产物与平台回执分开报告。

## 原则

应用前读对应叶子。

- **Authority Order**（principle-authority-order）缺字段或来源冲突时裁决。
- **Ground Before Act**（principle-ground-before-act）采信任务、版本、文件前核实。
- **One Source**（principle-one-source）恢复需求或设计时确定有效来源。
- **Verify Around Writes**（principle-verify-around-writes）写入和节点放行前后核验。

## 执行

主会话先读取 MCP input schema。使用 get_task_info(task_number=...)、get_story_info(story_num=...)。可以用 dev-cli mcp <tool> -h 确认参数，选定一种传输，未知结果先回查。按需读取同目录的 `sources.md`。业务证据标 [已核实]、[推断] 或 [未知]。

所有平台动作、版本操作、文件写入和提交均在主会话执行。本地源码调查和反证可委派给原生 `Explore`，附锚点、疑点和证据路径，仅返回证据位置、反例和缺口。平台查询由主会话补齐。无法确认只读权限或缺少原生能力时，由主会话自行核查，不改派可写代理。

首次使用门禁读同目录的 `gates.md`。清单中的 gate 指交接技能内的动作校验器。每项写入前执行 `python3 "<安装根>/skills/dev-hub-task-handoff/scripts/check_gate.py" before <动作> <回执.json>`，回读后以 after 重跑。非零退出停止依赖步骤，只有 handoff 明确列出的平台拒绝可凭独立核验走警告分支。未执行不得报告通过。每次操作重新核对目标，保留成功部分和具体阻塞。
