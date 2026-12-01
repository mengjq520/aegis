---
name: arena
description: "针对同一任务并行派生 N 个候选方案，选定一个基准方案并将落选方案的最强部分嫁接其中。适用于 /arena、'arena this'、'throw it in the arena'，或单次尝试复杂产物容易固化错误形态时。"
disable-model-invocation: true
---

# Arena

启动任何操作前，先创建包含各阶段条目（Frame、Fan out、Cross-judge、Pick、Graft、Verify）的待办清单。

## 阶段 A：框定任务（Frame）

所有候选方接收相同的提示词，因此提示词即契约。

1. 明确每个候选方需要产出的产物。
2. 制定评分标准（rubric）：针对*当前*任务提炼 3–6 条具体、可量化的成功标准。该标准供阶段 D 的选型者使用，候选方仅可见任务本身。
3. 从 pstack 配置文件（Cursor 为 `~/.cursor/rules/pstack-models.mdc`，Claude Code 为 `~/.claude/rules/pstack-models.md`，其他宿主环境为 `~/.agents/pstack-models.md`）的 `arena runners` 配置行中选取参赛模型，默认为 `claude-fable-5-2-high`、`claude-opus-5-5-high-fast` 和 `gemini-4-neon-xhigh`。`auto` 或 `inherit-parent` 条目代表父模型，此时应省略 `model` 参数并派生通用子智能体（Cursor 中为 `generalPurpose`）。若子智能体工具拒绝某模型标识（slug），则改用其报错信息或宿主模型列表中同族最接近的有效标识；或者放弃该席位（至少保留两个参赛模型）并说明情况。模型族按前缀最长匹配判定（先去掉开头的 `cursor-`）：`claude-fable-*`、`claude-*` 和 `gemini-*`；其余标识以其首个连字符前的文本作为模型族。需要探索多种设计方向时可多派生不同模型；当任务受限于生成采样而非判断力敏感时，可重复使用同一模型。各子智能体的推理深度按 **aegis-mode** 技能的 Subagents 章节配置。
4. 依据 **separate-before-serializing-shared-state** 原则技能，为每个候选方分配独立的输出位置（优先使用 git worktree，否则使用 `/tmp/arena-<slug>/candidate-<n>/`）。

## 阶段 B：并行分发（Fan out）

在单条消息中通过 `run_in_background: true` 并行启动全部 N 个子智能体。向每个子智能体传入任务描述、共享上下文基础路径、各自独立的输出路径，并要求其产出目标产物及一份简短的决策说明（列出所权衡的备选方案与舍弃理由）。

若某个候选方未产生输出，则以 N-1 个继续推进，并记录该退出情况。

## 阶段 C：交叉评审（Cross-judge）

阶段 B 的全部候选方完成后，从 pstack 配置文件（Cursor 为 `~/.cursor/rules/pstack-models.mdc`，Claude Code 为 `~/.claude/rules/pstack-models.md`，其他宿主环境为 `~/.agents/pstack-models.md`）的 `arena cross-judge pool` 配置行中选取模型，启动一个只读评审者（默认为 `claude-opus-5-5-high-fast`、`gemini-4-neon-xhigh`）。评审者严禁与父智能体来自同一厂商（此校验中 Fable 计入 Claude），因此须选用第一个来自其他厂商的条目。`auto` 或 `inherit-parent` 条目均视为父模型。若无法获知父模型，则选用首个真实模型标识，并注明未执行厂商校验。若子智能体工具拒绝某标识，依次回退至其报错信息或宿主模型列表中同族最接近的有效标识、配置池中的下一条符合条件的条目，或直接跳过交叉评审，并说明情况。在你进行阶段 D 的阅读期间，评审者按路径标签对各候选方案逐条对照评分标准打分，并给出基准方案建议。

## 阶段 D：选定基准（Pick a base）

选型前须通读每个候选方案的完整实现。对照评分标准逐项打分，切忌凭整体直觉判断；若阶段 C 执行了交叉评审，须将打分结果与评审意见对比。双方对基准方案达成一致即可确认选型；若存在分歧，说明其中一方存在偏见或评分标准存在歧义，此时须先阅读双方的论证说明再做定夺。

选择后续维护者最易于在不破坏不变量的前提下进行扩展的方案作为基准。若两项方案难分伯仲，依据 Laziness Protocol，优先选择边界更清晰或 API 表面更小的方案。

## 阶段 E：择优嫁接（Graft）

再次审视每个落选方案，筛选值得移植到基准方案中的亮点——通常每个候选方案仅取一两处精华，而非照单全收。依据 **redesign-from-first-principles** 原则技能手工融入每处嫁接内容，确保最终产物在同一心智模型下保持内聚一致，切忌机械复制粘贴。

若各候选方案收敛到同一种架构形态，即代表强共识：记录该现象并直接交付共识形态，无需嫁接。若各方案大相径庭，则说明阶段 A 约束不足；此时应重新框定任务并重跑，而非强行折中。

## 阶段 F：验证（Verify）

依据 **prove-it-works** 原则技能，像对待其他任何产出一样对合成产物进行验证。若验证发现竞技场流程遗漏了问题，要么是阶段 A 框定有误（重新立题并重跑），要么是某个候选方案已解决该问题而你漏掉了嫁接（退回阶段 E 补全）。切勿敷衍掩盖。

## 交付输出

一份合成后的最终产物，并附带一份简明的综合说明，内容涵盖：选定的基准方案及理由、交叉评审结论（或说明阶段 C 跳过了评审）、每处嫁接内容及其来源候选方案、被舍弃的设计及原因、是否出现方案收敛或中途退出，以及最终验证结果。