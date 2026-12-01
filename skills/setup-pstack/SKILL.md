---
name: setup-pstack
description: 配置 pstack 各角色使用的模型及其推理预算。检测当前可用模型，并写入一条始终生效的规则以覆盖技能默认配置。适用于 /setup-pstack、"configure pstack models"、"pstack budget" 或更改 pstack 模型选择。
---

# 配置 pstack

写入 pstack 的模型配置，每个角色对应一个模型：

- **Cursor：** `~/.cursor/rules/pstack-models.mdc`，一条始终生效的规则。
- **Claude Code：** `~/.claude/rules/pstack-models.md`。Claude Code 会在每次新会话中加载 `~/.claude/rules/` 下的所有文件。
- **其他所有运行环境**（Codex、Pi、OpenCode 等）：`~/.agents/pstack-models.md`。这些环境不会自动加载该文件，因此 pstack 技能会在选择模型时主动读取它。

下文的“配置文件”指当前运行环境对应的上述文件。在 Claude Code 中，若该文件不存在，则改为读取 `~/.agents/pstack-models.md`（旧版技能曾写入该路径）。

## 步骤

### 1. 检测可用模型

枚举当前会话中可传递给子代理的模型标识（slug）（Cursor `Task`、Claude Code `Agent`、OpenCode `task`、Codex `spawn_agent`），这是最可靠的来源。如果当前运行环境还提供列出用户模型的命令（例如 `opencode models` 或 `pi --list-models`），优先调用该命令以确保列表完整。若无法检测到任何模型，请让用户粘贴其有权访问的模型标识。切勿写入未经确认可用的真实模型标识。别名 `inherit-parent` 和 `auto` 虽不在检测结果中，但始终有效。

### 2. 加载当前状态

默认的角色-模型映射即下方步骤 5 所示的规则结构。如果配置文件已存在，读取该文件，将其中的 `# budget` 行与各角色值作为当前选择；否则从上述默认值开始。若某行的角色不在步骤 5 中（例如 `hardest tasks`、`architect runners`、`reflect tooling` 或 `why investigators`），说明其属于已废弃角色，直接删除。

旧版默认值曾在评审席位中使用过其他 Gemini 模型以及后来的 `gemini-4-neon-high`。因此，在任何配置文件中，评审类角色（`arena runners`、`arena cross-judge pool`、`interrogate reviewers`）里出现的 `gemini-4-neon-high`，或除 `gemini-4-neon-*` 之外的 `gemini-4-*` 条目，均视为旧版默认值，一律替换为 `gemini-4-neon-xhigh`。处于其他推理等级的 Gemini 4 Neon 条目属于用户自主选择，予以保留。向用户说明替换了哪些条目。

不包含 `# defaults: 3` 行的配置文件来自旧版配置。旧版配置会为每个角色写入一行，因此其中部分值属于旧版默认值而非用户选择。在进入步骤 3 前，替换以下值：

- 若 `arena cross-judge pool` 列表恰好包含一个 `claude-fable-*` 条目、一个 `claude-opus-*` 条目和一个 `gemini-*` 条目（顺序不限），则替换为该角色在步骤 5 中的列表。Fable 与 Opus 同属一家厂商，因此 Fable 能参与评审的场景 Opus 同样可以。
- `# budget: unlimited` 行替换为 `large`，因为没有任何角色会在高于 `xhigh` 的等级下运行。
- 若配置文件同样不包含 `# defaults: 2` 行，则匹配 `grok-*` 的标识视为旧标识。`feature, refactoring`、`bug-fix`、`perf-issue`、`hillclimb` 或 `swarm workers` 中的旧标识替换为该角色在步骤 5 中的默认值。在评审类角色（`arena runners`、`arena cross-judge pool`、`interrogate reviewers`）中，若列表恰好包含一个 `claude-opus-*` 条目和一个旧标识（顺序不限），则替换为该角色在步骤 5 中的列表。在任何其他列表中，每个旧标识均替换为 `claude-opus-5-5-high-fast`。

其余所有值均视为用户自主选择并予以保留，包括其他角色中的旧标识以及所有的 `inherit-parent` 或 `auto`。向用户说明替换了哪些值。

### 3. 设定预算、映射并确认

**(a) 询问推理预算。** 优先使用结构化提问工具（Cursor 中的 `AskQuestion`、Claude Code 中的 `AskUserQuestion`、OpenCode 中的 `question`），而非自由文本对话。提供以下三个选项并保持标签原样；若规则中已有预算记录，则说明当前预算；若无现有规则，说明 `large` 对应技能默认配置。

- `large — xhigh reasoning`
- `medium — high reasoning`
- `small — medium reasoning`

**(b) 应用预算。** 基于技能默认值构建工作映射表；若为重新运行，则保留先前按模型家族、列表或别名（`inherit-parent`、`auto`）修改过的角色配置。模型家族按 **arena** 技能阶段 A（Phase A）的定义划分，因此 Fable 单独构成一个家族。每个角色都有一个目标推理强度（target effort），即将其默认值按预算进行平移：`large` 保持不变，`medium` 降低一档，`small` 降低两档，强度阶梯为 `xhigh` > `high` > `medium` > `low`。没有任何角色会在高于 `xhigh` 的等级运行；已处于阶梯底端的目标值保持在底端。大多数默认值位于 `xhigh`，各预算标签即标明了这些默认值降档后的位置。将该角色中每个真实模型标识（包括评审列表中的条目）的强度词元设为该角色的目标强度。强度词元位于标识末尾，或位于末尾 `fast` 之前。若调整后的结果不在已检测到的模型标识中，则选用同一家族内强度不超过目标值的最高可用标识；若仍无可用标识，则将该角色标记为需要用户手动选择。`inherit-parent` 和 `auto` 保持不变。因此，`medium` 会将 `claude-opus-5-5-xhigh-fast` 转为 `claude-opus-5-5-high-fast`，将 `claude-opus-5-5-high-fast` 转为 `claude-opus-5-5-medium-fast`；`small` 则分别转为 `claude-opus-5-5-medium-fast` 和 `claude-opus-5-5-low-fast`。Opus 5.5 始终使用其 `-fast` 标识，因此所有 Opus 5.5 值均以 `-fast` 结尾。Fable 5.2 和 Gemini 没有 fast 标识，切勿写入 `-fast` 后缀。Gemini 4 Neon 的标识范围为 `low` 至 `xhigh`，没有 `max` 或 `fast` 标识，因此其席位默认运行于最高档 `gemini-4-neon-xhigh`。评审类角色中的 Gemini 4 Neon 条目取其自身的目标强度（以 `xhigh` 为基准按预算平移）：`large` 保留 `gemini-4-neon-xhigh`，`medium` 写入 `gemini-4-neon-high`，`small` 写入 `gemini-4-neon-medium`。

**(c) 展示角色配置并确认。** 列出每个角色及其对应模型，将不在已检测集合中的真实标识标记为需要手动选择，并同时列出步骤 2 删除的每一行。询问用户是否按当前配置生效或修改特定角色，并提供 `xhigh` 及以下等级的已检测模型以及 `inherit-parent` 和 `auto`（两者均表示：该角色使用父级对话模型，这也是 Auto 模式用户保持 Auto 运行的方式）作为可选项。优先使用结构化提问工具，而非自由文本对话。对于评审类角色（`arena runners`、`interrogate reviewers`），配置值为列表，列表中每个条目（包括别名条目）对应运行一个子代理，因此列表长度决定了并发子代理数量。`arena cross-judge pool` 同样为列表，但 **arena** 仅运行一名裁判；它会按列表顺序尝试与父级模型不同厂商的条目，因此请按偏好顺序排列。Fable 与其他 Claude 模型同属一家厂商。`inherit-parent` 或 `auto` 永远不会担任裁判。`swarm workers` 是所有 worker 的默认模型，除非竞速或对比实验为各分支单独指定其他模型。

### 4. 校验

写入的每个真实模型标识都必须位于已检测集合中，且推理强度不超过 `xhigh`。`inherit-parent` 和 `auto` 始终通过校验。若所选真实标识不可用，立即停止并重新询问用户。

### 5. 写入规则

按以下格式写入配置文件：包含 `# defaults: 3` 行、带有选定预算标签及其对应推理强度的 `# budget` 行，以及每个角色一行（使用与 **aegis-mode** 相同的角色标签）。在 Cursor 中，需包含下方带有 `alwaysApply: true` 的 frontmatter；在其他运行环境中，写入时省略 frontmatter（直接从第一行 `#` 注释开始）。覆盖整个文件，以保证重复运行时的幂等性。文件格式如下：

```
---
description: pstack per-role model choices (overrides skill defaults)
alwaysApply: true
---
# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model (omit the subagent `model` and spawn a general-purpose subagent). Alias entries in a panel list still count toward its fan-out.
# defaults: 3
# budget: large (xhigh)
feature, refactoring: claude-opus-5-5-xhigh-fast
bug-fix: claude-opus-5-5-xhigh-fast
perf-issue: claude-opus-5-5-xhigh-fast
hillclimb: claude-opus-5-5-xhigh-fast
judgment and prose: claude-opus-5-5-xhigh-fast
arena runners: claude-fable-5-2-high, claude-opus-5-5-high-fast, gemini-4-neon-xhigh
arena cross-judge pool: claude-opus-5-5-high-fast, gemini-4-neon-xhigh
swarm workers: claude-opus-5-5-high-fast
interrogate reviewers: claude-fable-5-2-high, claude-opus-5-5-high-fast, gemini-4-neon-xhigh
```

### 6. 确认完成

告知用户已写入的具体文件路径。在 Cursor 和 Claude Code 中，配置将在新会话中生效；在其他运行环境中，pstack 技能会在选择模型时读取 `~/.agents/pstack-models.md`。重新运行本技能即可更新配置。

### 7. 提供验证技能（可选）

检查项目是否已具备驱动真实应用以验证改动的机制（例如 `verify-*` 技能或现有测试框架）。若无，询问用户一次：“是否需要创建一个项目级验证技能，让代理能像用户一样操作应用并验证改动有效？我可以通过 /create-verification-skill 生成。”若用户同意，调用 `/create-verification-skill`（无论 pstack 安装在工作区、用户目录还是插件中均可解析）；若用户拒绝，直接继续，不再追问。

### 8. 提供形式化验证技能（可选）

检查项目是否已存在形式化验证技能（即针对代码运行模型检测器、定理证明器或其他验证工具的项目技能）。若无，询问用户一次：“是否需要创建一个形式化验证技能，让代理证明代码的关键属性在作用域内的所有情况下均成立，而不仅限于测试覆盖的用例？我可以通过 /create-formal-verification-skill 生成。”若用户同意，调用 `/create-formal-verification-skill`（无论 pstack 安装在工作区、用户目录还是插件中均可解析）；若用户拒绝，直接继续，不再追问。