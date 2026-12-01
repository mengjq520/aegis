---
name: swarm
description: "扇出 N 个并行 worker，全部收拢后返回单一报告。适用于 /swarm、'swarm this'，或并行覆盖、竞速、严苛验证（gauntlets）与探索任务。"
disable-model-invocation: true
---

# Swarm

## 启动

启动任何任务前，先创建包含以下各阶段条目的待办清单：

1. 框定（Frame）
2. 扇出（Fan out）
3. 聚合（Aggregate）
4. 报告（Report）

## 阶段 A：框定（Frame）

1. 明确完成判据（done predicate）以及 swarm 必须返回的产物或报告。
2. 确定执行形态：切分切片并行、让 N 个 worker 基于相同简报（brief）竞速，或两者混合。若采用竞速或混合形态，在派发前声明采用 `first pass`、`rank all` 还是 `best-of`。
3. 从 pstack 配置文件的 `swarm workers` 行选取 worker 模型（Cursor 中为 `~/.cursor/rules/pstack-models.mdc`，Claude Code 中为 `~/.claude/rules/pstack-models.md`，其他宿主环境中为 `~/.agents/pstack-models.md`）。若文件或该配置行缺失，使用 `claude-opus-5-5-high-fast`。若配置为 `auto` 或 `inherit-parent`，则省略 `model`，使 worker 运行在父级模型上。若子智能体工具拒绝某个模型标识（slug），改用默认值并予以说明；若默认值也被拒绝，则从报错信息或当前宿主环境的模型列表中选取同系列最接近的有效标识。若开展模型竞速，需预先指明各分支（arm）所用的模型。依据 **aegis-mode** 技能的 Subagents 章节，按任务需求为每个子智能体选定推理强度。
4. 若 worker 涉及写操作，为其各自指定独立的可写输出。当 worker 用于验证或度量 commit 时，每份简报须指明精确的 SHA；涉及度量的简报还须指明方法（样本数、单次样本定义、执行顺序）。worker 须在结果中同时记录这两项信息。

## 阶段 B：扇出（Fan out）

在单条消息中一次性派发全部 N 个 worker，参数设为 `subagent_type: generalPurpose`、`environment: "cloud"`、`run_in_background: true`，并传入第 3 步选定的模型（若为 `auto` 或 `inherit-parent` 则留空不设）。仅当 worker 需要访问用户本机资源时，才使用 `environment: "local"`。

若 worker 必须从非默认的已推送分支启动，传入 `cloud_base_branch`。

**其他宿主环境。** 上述参数属于 Cursor 的 `Task` 工具，`environment: "cloud"` 用于运行 Cursor 云端智能体。在其他宿主环境中，使用其对应的子智能体工具：Claude Code 中为 `Agent`（`subagent_type: general-purpose`），OpenCode 中为 `task`（`subagent_type: general`），Codex 中为 `spawn_agent`。在这些环境中 worker 于本地运行，因此需为每个 worker 分配独立的 worktree 或输出路径。保留简报（brief）与模型设置，舍弃当前工具不支持的参数。若宿主环境没有子智能体工具（如未安装扩展的 Pi），则由你自行依次串行运行各 worker。

每份简报必须独立完整，包含目标、范围、精确的切片或竞速分支、验证方式以及报告要求。报告须采用 `PASS`、`ISSUES` 或 `BLOCKED` 状态并附带证据。只要 worker 能证实存在缺陷，就应报告 `ISSUES` 并列出其能证实的所有问题，而非只报第一项。

若某个 worker 掉线，基于其余 N-1 个继续推进并记录在案。

## 阶段 C：聚合（Aggregate）

读取各 worker 的终态结果。若某份结果未记录其简报中所指定的 SHA 与方法，则丢弃该结果并重新派发该 worker 一次；若第二次仍缺失，则记为一处缺口（gap）。缺口不计为通过。对于覆盖型任务，每个必需切片都必须有结果；对于竞速型任务，按预先声明的筛选规则执行，采用 `first pass`、`rank all` 或 `best-of`。严禁直接粘贴 worker 的原始输出转储。

## 阶段 D：报告（Report）

在对话中返回单一汇总报告，包含结果表、单行问题摘要、缺口（gaps）或掉线（dropouts）情况，以及（若使用竞速）所采用的竞速规则。