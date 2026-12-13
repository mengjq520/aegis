---
name: devhub-mode
description: 按当前授权选择一个交付节点或完整交付清单。
disable-model-invocation: true
---

# Dev Hub

继承基础工程原则。先读当前项目安装副本，记录实际调用的技能绝对路径与 SHA-256。缺少指定技能报 SKILL_NOT_INSTALLED。按当前请求和任务详情选择一个入口，说明理由，把该清单步骤复制进待办。节点授权取头部与当前指令的交集，显式限定优先，历史记录不扩大授权。

首次和切换节点时输出 `锚点 任务 <编号> | 版本 <目标版本> | 阶段 <节点> | 范围 <任务范围> | 完成 <完成条件>`。缺项先查权威来源，只有故事时以故事号定位，取得任务号后更新。阶段产物与平台回执分开报告。

## 原则

应用前读对应叶子。

- **Authority Order**（principle-authority-order）缺字段或来源冲突时裁决。
- **Ground Before Act**（principle-ground-before-act）采信任务、版本、文件前核实。
- **One Source**（principle-one-source）恢复需求或设计时确定有效来源。
- **Verify Around Writes**（principle-verify-around-writes）写入和节点放行前后核验。

## Playbook

| 请求范围 | 读取 |
| --- | --- |
| 仅接入、需求分析或澄清 | playbooks/requirement.md |
| 仅设计或修订说明书 | playbooks/design.md |
| 仅回填设计与上传 | playbooks/writeback.md |
| 关闭、工时、创建或启动后继任务 | playbooks/handoff.md |
| 仅按设计拆开发任务 | playbooks/dev-task.md |
| REL-03 | playbooks/release.md |
| 明确要求完整交付 | playbooks/delivery-full.md |

明确的工程开发、修复、性能或重构仍读基础层对应清单，套用当前节点授权。只有任务号且意图不明确时先查详情，不默认完整交付。

## 执行

主会话先读取 MCP input schema。使用 get_task_info(task_number=...)、get_story_info(story_num=...)。可以用 dev-cli mcp <tool> -h 确认参数，选定一种传输，未知结果先回查。按需读取 references/sources.md。业务证据标 [已核实]、[推断] 或 [未知]。

所有平台动作、版本操作、文件写入和提交均在主会话执行。委派只允许 devhub-agent，首行要求先读本目录 worker.md，附锚点及证据指针。通用技能不得改派可写代理。没有适用代理时主会话自检。

首次使用门禁读 references/gates.md。下文 gate 指项目安装根下的 scripts/gate/check.py。每项写入前执行 `python3 "<安装根>/scripts/gate/check.py" before <动作> <回执.json>`，回读后以 after 重跑。非零退出停止依赖步骤，只有 handoff 明确列出的平台拒绝可凭独立核验走警告分支。未执行不得报告通过。每次操作重新核对目标，保留成功部分和具体阻塞。
