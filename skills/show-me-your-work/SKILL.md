---
name: show-me-your-work
description: "为长时运行或无人值守任务保留可审查的决策轨迹：采用 TSV 日志，每条决策占一行（包含内容、原因、证据、结果）。默认本地保存；当审查者需要依据轨迹确认结果可信度时提交至仓库。适用于 /show-me-your-work、自主运行或多阶段执行，以及人工暂离后回来审查的工作。"
disable-model-invocation: true
---

# 展示你的工作

只维护一份权威日志。

## 日志格式

单一 TSV 文件，每条决策占一行。单元格保持单行。证据必须是指向性指针，而非大段文字。

复制 `references/decision-log-template.tsv`（表头行）以创建全新日志。各列定义如下：

- **ts.** ISO8601 时间戳。
- **phase.** 所属阶段或工作流。
- **decision.** 做了什么选择或执行了什么操作，限一行。
- **why.** 用直白语言说明原因。若受某项原则驱动，直接讲清道理，不要堆砌术语标签。
- **evidence.** 用于佐证的链接或路径：commit SHA、PR 编号、`file:line`，或产物、Trace、截图路径。严禁写成段落。
- **result.** 结果或判定状态：`tests green`、`reverted`、`pixel-diff 0`、`INCONCLUSIVE`、`open`。

示例如下，表述直白，便于审查者一目了然：

```
ts	phase	decision	why	evidence	result
2026-05-24T09:02:00Z	frame	counted the work first, about 100 components and roughly 75 hours	wanted to know the size before starting a long run	commit 3a9f1c2	found 5 things to sort out before starting
2026-05-24T09:40:00Z	harness	took screenshots of the old version before changing anything	so we can compare old against new and catch any visual change	scripts/snapshot.sh, baseline/	saved 120 reference screenshots
2026-05-24T11:15:00Z	widget	moved the widget styles over without changing how it looks	keep the change small and the result identical	commit 7c21e0a, pixel-diff 0	looks identical, tests pass
2026-05-24T12:30:00Z	widget	threw out a helper's work because its screenshots were blank	checked the real files instead of trusting its summary	worktree reset	reverted, tightened the instructions for next time
```

## 记录日志行

按向队友口述工作进展的方式书写每条记录。语言直白、动作具体，杜绝 AI 腔与抽象行话（**unslop** 技能同样适用于日志文本）。

使用辅助脚本 `scripts/log.sh <logfile> <phase> <decision> <why> <evidence> <result>`。该脚本会自动填充 `ts`、在首次使用时写入表头、清理多余的制表符/换行符，并对以 `=`、`+`、`-` 或 `@` 开头的单元格加上单引号前缀。直接用 `printf` 追加行也可行，但如果单元格内容来自生成文本或用户输入，务必同样处理上述特殊字节。

只记录决策点与检查点，而非事无巨细地记录每次操作：例如选择了某条分支路线、完成某单元及其验证结果、发生转向或回滚及其触发原因、暴露出阻塞项、修复了卡点门禁。对于循环执行，每次迭代记录一行。跳过琐碎且不言自明的操作。

一次运行（run）指单次 Agent 对话，包含其后续轮次及任意上下文摘要。接续（pickup）、替换 Agent 或开启新会话均视为开始一次新的运行。当某次运行向已有记录的日志追加内容时，其首行（以及在另一运行写入 `start` 行之后的首次追加行）必须将 `phase` 设为 `start`。因此，运行在后续轮次回到同一日志时，应先读取日志末尾几行，确认期间是否有其他运行写入过内容。`start` 行需标明此前非本次运行所写记录的 `ts` 时间范围，其 `evidence` 列标明本次运行的标识（如 Agent ID）。`start` 阶段不得用于其他任何用途。

## 存储位置

默认情况下，日志属于过程工作产物，不提交至仓库。单任务保存在工作目录的 `decisions.tsv`，多任务并行时保存在 `.audit/<task-slug>.tsv`，并保持在 git 跟踪之外。

仅当任务复杂度较高、审查者需要依赖完整轨迹来建立对结果的信任时，才将其提交。

## 规则

- 仅追加（Append-only）。误判或错误操作通过新增一行进行覆盖取代，严禁修改或删除历史记录。
- 优先采用已提交脚本产出的证据，而非手工一次性产物（遵循 **encode-lessons-in-structure** 原则技能）。

## 对照对话记录审计日志

在运行结束、交付结果前，核查日志是否如实反映情况。从当前活动工作区的会话目录读取本次运行的对话记录（transcript）：在 Cursor 中，为系统提示词指定的 `agent-transcripts/` 目录；在 Claude Code 中，为 `~/.claude/projects/<slug>/`（工作区路径中所有非字母和数字的字符均替换为 `-`）；在 Pi 中，为 `~/.pi/agent/sessions/--<slug>--/`；在 Codex 中，为 `~/.codex/sessions/` 下首行 `payload.cwd` 等于当前工作区路径的文件。严禁跨项目目录进行通配符匹配，否则会误读无关的私密对话。将本次运行写下的日志行与实际执行过程逐一核对。本次运行的每段记录均起于其自身的 `start` 行（若日志由本次运行创建，则起于首行），止于其他运行的下一个 `start` 行：

- 核查每一行是否都对应真实发生的决策或操作。
- 核查每行的 `evidence` 是否可解析，且能证明该行所声称的内容。
- 凡是影响了最终工作但未记录的分支选择、策略转向或已放弃方案，均属遗漏，须补录。

修正日志本身，而非篡改既成事实。审计过程绝不编辑或删除任何已有行，哪怕是虚构的记录。若某行既未记录真实决策也未记录真实操作，或其结论、证据有误，应新增一行加以覆盖取代，写明实际经过并提供可解析的证据指针。本次审计不核查超出本次运行区间的历史记录；但若本次运行自身的验证表明其中某条有误，则按常规误判处理，新增行予以覆盖取代。

## 轨迹的跨模型审查

在交付结果前，启动一个使用不同厂商模型的子 Agent（不得使用执行本任务的同源模型；自我审查不能替代跨模型审查）。子 Agent 读取审计轨迹与本次运行的对话记录，随后标出用户应重点关注的事项。这并非重做一遍任务，而是扫描其中欠妥或存在风险之处。参照 **aegis-mode** 技能中的“Subagents”章节，为任务选择恰当的子 Agent 推理等级。

- 证据薄弱或缺失的决策记录。
- 跳过验证步骤，或声称已验证但在对话记录中缺乏实证的情况。
- 事后复盘显露出风险的选择（过早决策、范围蔓延、掩盖表象问题）。
- 粗略浏览时容易忽略的缺口或遗漏。

凡是产出了决策轨迹的运行，每次回复末尾均须附带“Attention”小节。首行单独列出审查者模型（`reviewed by <model>`），随后逐条列出指向具体日志行或时间节点的风险标记。“No flags”为有效结论；仅填模型名称则无效。

## 审查轨迹

从上至下通读日志，顺着证据指针追踪核查并进行抽检。GitHub 会将已提交的 TSV 文件自动渲染为表格；在终端中可执行 `column -s$'\t' -t decisions.tsv` 进行对齐查看。

## 组合复用本技能

其他技能应将自身的审计轨迹路由至此，而非另起炉灶。通过技能名称引用本技能，并将格式定义全权交由其管理，勿重复声明各列规范。