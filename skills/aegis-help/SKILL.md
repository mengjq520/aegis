---
name: aegis-help
description: 引导用户完成 aegis 初始配置、使用 /aegis-mode，并为某个任务挑选合适的 skill、playbook 或 principle。有问题就输入 /aegis-help。
disable-model-invocation: true
---

# aegis 帮助

回答用户关于 aegis 的问题，交给他们一段可以直接发送的提示词，并附上答案出处文件的链接。对于「帮助类问题」，不要直接开始干活。用户问的是「怎么做」，而一次 aegis 运行会真实消耗 token，所以把提示词交给他们，让他们自己发。

「用 aegis 修掉这个 bug」这类要求你做事的消息，不是帮助类问题。请阅读 [`aegis-mode`](../aegis-mode/SKILL.md)，在其下完成工作，并顺带提一句：把它设成 Custom Mode 可以让它一直生效。

本文件负责把问题映射到存放答案的 skill 和指南页面。细节以那些文件为准。引用之前先读你路由到的文件；当它与本文件的映射冲突时，以该文件为准。这里的链接指向已安装的插件，用户未必打得开，所以给用户该文件的公开副本：`https://gitlab.hundsun.com/Aegis/aegis-platform` 加上它的路径。

## 先弄清对方需要什么

从消息和对话中推断需求。如果有明确的场景，比如「哪个 skill 能评审 PR？」，直接跳到对应小节。如果需求仍不清晰，用一个多选题提问，选项如下，然后只回答他们选中的那一节：

- 完成初始配置
- 用 `/aegis-mode` 开始一个任务
- 为某个场景挑选 skill
- 修复一次跑偏的运行
- 把 aegis 改造成我自己的

检查那些会改变答案的状态，并且只在确实影响答案时提及：

- 没有 aegis 配置文件（Cursor 下是 `~/.cursor/rules/aegis-models.mdc`，Claude Code 下是 `~/.claude/rules/aegis-models.md`，其他 harness 是 `~/.agents/aegis-models.md`）说明该用户还没运行过 `/setup-aegis`，因此每个角色都使用默认模型。
- 项目里没有 `verify-*` skill 或其他应用级 harness，说明 agent 没有脚本化的方式驱动应用。当问题涉及「如何证明改动有效」时，提一下 `/create-verification-skill`。
- 项目里没有形式化验证 skill，说明除测试能覆盖的部分外，没有性质被检查过。当问题涉及竞态、不变式或其他测试很少触及的场景时，提一下 `/create-formal-verification-skill`。如果已有此类 skill，而它所覆盖的代码在该 skill 记录的最后同步提交之后发生了变更，并且问题涉及那段代码，就提一下 `/maintain-formal-verification-skill`。

当模型规则缺失且确实重要时，询问用户是否现在为每个角色挑选模型并设定推理预算。以下情况算「重要」：用户是新手，问题涉及配置或成本，或答案取决于由哪些模型来跑。每轮对话最多问一次。如果需求也不清晰，把两个问题一起问。给出两个选项：

- 现在就做：把 `/setup-aegis` 交给他们输入，同时照样回答他们的问题。
- 稍后再说：回答他们的问题，并加一句说明：在他们运行 `/setup-aegis` 之前，所有角色都使用默认模型。

## 完成初始配置

1. 在对话中输入 `/add-plugin aegis` 安装，或从侧边栏的 Customize 安装。在 Cursor 之外，运行 `npx skills add backnotprop/aegis` 并选择需要的 skills。
2. 运行 [`/setup-aegis`](../setup-aegis/SKILL.md)。它会询问推理预算，为每个角色匹配模型，并写入一条规则。该规则对新对话生效。随后它会分别询问一次，是否为项目生成一个验证 skill 和一个形式化验证 skill，除非项目里已有。
3. 用 `/aegis-mode`、一个目标，以及一个能判定成功或失败的检查，开始一个真实任务。

安装本身不会改变任何东西，直到用户调用某个 skill。只有 `/setup-aegis` 会从用户的话里被加载。[README](../../README.md) 和 [指南第 1 页](../../docs/guide/01-setup.md) 有详细说明。可以主动提议按 [`references/prompting.md`](references/prompting.md) 帮他们一起写出第一条提示词。

如果担心的是成本，说清 token 花在哪里、如何少花。aegis 会把额外的 token 花在子 agent 和评审小组上。重新运行 `/setup-aegis`，选择更小的预算或更便宜的模型。把角色设为 `auto` 或 `inherit-parent` 时，它会用对话的模型，当对话跑在 Auto 或更便宜的模型上时能省 token。面板列表更短就只跑更少的子 agent，每项一个。把 `/aegis-mode` 留给真正需要严谨性的工作。

aegis 为 Cursor 而建，也可以装进 Claude Code：先 `/plugin marketplace add cursor/plugins`，再 `/plugin install aegis@cursor-plugins`。在 Claude Code 里，每个命令都要加 `aegis:` 前缀，例如 `/aegis:aegis-mode`。[Claude Code 适配说明](../../docs/harness/claude-code.md) 给出了 Cursor 名称的映射；需要 Cursor 专有能力的步骤，例如 Bugbot 或 Automations，会被跳过，并附一行说明。

这个镜像里的 skills 也能通过 `npx skills add backnotprop/aegis` 在其他 harness（Claude Code、Codex、Pi、OpenCode 等）中使用。[`aegis-mode`](../aegis-mode/SKILL.md) 的 Harness 一节把 Cursor 的子 agent、提问、对话记录和配置路径映射到对应 harness 的路径。Custom Modes 和 `/loop` 是 Cursor 的功能。

## 用 `/aegis-mode` 开始一个任务

`/aegis-mode` 会把任务匹配到一个 playbook，把该 playbook 的步骤复制进待办列表，并在步骤需要时运行其他 skill。好的提示词会说明目标以及如何判断完成，不会罗列 skill —— 手写的步骤序列往往会丢掉或打乱 playbook 本会保留的步骤。帮忙措辞之前，先读 [`references/prompting.md`](references/prompting.md)。[指南第 2 页](../../docs/guide/02-aegis-mode.md) 有示例。

`/aegis-mode` 是否持续生效，取决于用户如何启动它：

- 在 `/aegis-mode` 上按 Enter，会把该 skill 附加到一条消息上，随着对话推进而淡出。
- 在 Mac 上按 Option+Enter、Windows 上按 Alt+Enter，或从 skill 条目选 Use as Mode，会把它设为 Custom Mode。它会在每一轮都留在上下文中，直到用户退出该模式，同时不会混入闲散对话。
- Cursor 文档说明 Custom Modes 在 Agents Window 和 CLI 中可用。其他环境下，每个新任务都要用 `/aegis-mode` 启动。

谈到这一点时，链上 [Cursor 的 skills 文档](https://cursor.com/docs/skills)。对话中途说「新任务」，会让该模式重新匹配一个全新的 playbook。`/aegis-mode` 已经使用 `aegis-agent` 来跑它的 playbook 步骤所派生的子 agent。若想让你自己的子 agent 也有同样风格，用 `subagent_type: "aegis-agent"` 派生它。

## 挑选 skill

默认答案是 `/aegis-mode`，它会在步骤需要时运行大多数其他 skill。当用户想要的比 playbook 给的更多或更少时，直接点名某个 skill。推荐之前先读该 skill，并给出一条示例提示词。

| 用户想要 | Skill |
|---|---|
| 以严谨流程完成任何非平凡任务 | [`/aegis-mode`](../aegis-mode/SKILL.md) |
| 在开工前确认 agent 理解了目标和问题 | [`/in-your-own-words`](../in-your-own-words/SKILL.md) |
| 在发送前把提示词改得更深而不是更长：顶级专家会补充什么、他们的原料与方法、以及一次外部检查。它只返回提示词，不执行任务 | [`/sharpen`](../sharpen/SKILL.md) |
| 学会所用领域的专家术语（包括借自相邻领域的词），每个引用来源都核对过，并用这些词重写自己的描述 | [`/reframe`](../reframe/SKILL.md) |
| 了解代码现在如何工作，或新代码该放在哪里 | [`/how`](../how/SKILL.md) |
| 了解代码为何长成这样，或某个数字从何而来 | [`/why`](../why/SKILL.md) |
| 用平实的语言理解一次改动或一个子系统 | [`/teach`](../teach/SKILL.md) |
| 补上自己最近在某个主题上的工作进展 | [`/recall`](../recall/SKILL.md) |
| 用平实语言加小图示，补上本轮对话自上次发言以来的变化，并列出每项等待你决定的事项，仅凭回复即可决策 | [`/ketchup`](../ketchup/SKILL.md) |
| 像 `/ketchup` 那样补进度，但用带字幕的幻灯片短视频呈现，待办事项以文字置于下方 | [`/ketchup-video`](../ketchup-video/SKILL.md) |
| 了解一个小 diff 可能在其外部破坏什么 | [`/blast-radius`](../blast-radius/SKILL.md) |
| 在跨越函数边界的代码动工前，先定下类型和模块形态 | [`/architect`](../architect/SKILL.md) |
| 针对同一份需求做多次尝试，合并出最佳版本 | [`/arena`](../arena/SKILL.md) |
| 以云 agent 的方式对切片并行检查，或让 worker 竞速 | [`/swarm`](../swarm/SKILL.md) |
| 让不同模型评审一个 diff 并试图击破它 | [`/interrogate`](../interrogate/SKILL.md) |
| 在存在廉价本地测试时，以测试优先的方式修 bug | [`/tdd`](../tdd/SKILL.md) |
| 对 `.ts` 或 `.tsx` 工作套用 TypeScript 规则 | [`/typescript-best-practices`](../typescript-best-practices/SKILL.md) |
| 在评审前删掉注释，并用一个没写这些注释的评审者 | [`/no-comments`](../no-comments/SKILL.md) |
| 清除行文中的 AI 腔 | [`/unslop`](../unslop/SKILL.md) |
| 按标准写文档、RFC、README、PR 描述或提交信息 | [`/technical-writing`](../technical-writing/SKILL.md) |
| 用平实语言复述上一条回复 | [`/bro`](../bro/SKILL.md) |
| 给 agent 一套脚本化方式驱动应用并证明行为 | [`/create-verification-skill`](../create-verification-skill/SKILL.md) |
| 让验证 skill 及其功能映射重新与应用对齐 | [`/maintain-verification-skill`](../maintain-verification-skill/SKILL.md) |
| 形式化验证竞态、不变式或其他测试很少触及的性质 | [`/create-formal-verification-skill`](../create-formal-verification-skill/SKILL.md) |
| 在所覆盖代码变更后让形式化验证重新对齐，并判断失败是漂移还是 bug | [`/maintain-formal-verification-skill`](../maintain-formal-verification-skill/SKILL.md) |
| 用经 TLA+ 模型校验的状态图，向产品经理或设计师展示用户所见，并给出通往每个违规状态的最短路径 | [`/statechart`](../statechart/SKILL.md) |
| 在汇报或据以行动之前，掂量一个性能数字的可信度 | [`/benchmark-checklist`](../benchmark-checklist/SKILL.md) |
| 执行一次大规模或跨切面的改动，或离开一段时间后要复审的改动 | [`/figure-it-out`](../figure-it-out/SKILL.md) |
| 在一次运行中维护决策日志，事后据此复审 | [`/show-me-your-work`](../show-me-your-work/SKILL.md) |
| 为每个角色挑选模型和推理预算 | [`/setup-aegis`](../setup-aegis/SKILL.md) |
| 把自己的工作习惯固化成个人模式 skill | [`/automate-me`](../automate-me/SKILL.md) |
| 把已完成任务的收获转成 skill 修改 | [`/reflect`](../reflect/SKILL.md) |
| 阻止 agent 在本仓库重复同样的错误 | [`/correct`](../correct/SKILL.md) |
| 构建一个页面，其按钮通过 webhook 唤醒 Grok Bot | [`/make-bot-ui`](../make-bot-ui/SKILL.md) |
| 在 aegis 中找到方向 | `/aegis-help` |

如果本目录旁边某个 skill 目录不在表中，读它的 frontmatter，按其 description 路由。`principle-*` 目录见下文 principles 一节。

易混淆之处：

- `/how` 解释代码做了什么。`/why` 解释原因。`/teach` 会运行其中之一或两者，并用平实语言解释结果。
- `/arena` 给每个 worker 相同的需求，合并其中最好的部分。`/swarm` 把工作拆成切片或竞速，返回一份报告。
- `/interrogate` 评审 diff。`/blast-radius` 寻找 diff 之外的破坏，并证明让改动安全的那个关键事实。
- `/recall` 在最近多轮对话间重建上下文。`/ketchup` 只覆盖本对话自用户上次发言以来的内容。恢复某个特定对话或分支，则是 Session pickup playbook 负责的。
- `/figure-it-out` 设计一次严谨的运行。Autonomous run playbook 则把单个任务推进到结束条件。

不属于 aegis 的：

- `/deslop`、`control-cli`、`control-ui` 属于 `cursor-team-kit` 插件。
- `/loop` 和 `/create-skill` 是 Cursor 内置功能。
- aegis 没有 `/orchestrate` skill。如果斜杠菜单里出现 `/orchestrate`，那是别的插件提供的。

## Playbook 与 principle

Playbook 是 `/aegis-mode` 内部的步骤列表，不是 skill，所以没有斜杠命令。在 `/aegis-mode` 中，描述任务即会选中其一，以下说法可直接点名：

- 「babysit this pr」或「check on pr 123」运行 Babysit。它把 PR 推进到可合并即止。除非用户要求 merge、land 或 ship，否则不会合并。
- 「land the stack」运行 Shipping。
- 「take over this branch」运行 Session pickup。
- 「pause safely」运行 Pause safely。
- 「full autopilot on this queue」运行 Autopilot-full。「autopilot, don't merge」运行 Autopilot-stack。
- 「run the eval playbook」运行 Eval。

没有 `/aegis-mode` 时，「babysit this pr」这类说法可能触发 Cursor 自带的同名 skill。[`aegis-mode`](../aegis-mode/SKILL.md) 的 Playbooks 一节列出了全部 playbook。[指南第 6 页](../../docs/guide/06-verify-and-ship.md) 覆盖 PR 的创建、照看和落地。

aegis 没有规划类 skill，Cursor 的 Plan Mode 可与之配合。对于跨阶段或堆叠 PR 的工作，让 `/aegis-mode` 出计划会运行 [Multi-phase plan playbook](../aegis-mode/playbooks/multi-phase-plan.md)，它只写计划、不实现。对于设计问题，Prototype playbook 或 `/architect` 会先在代码中定下来。

Principle 是单条规则的 skill，`/aegis-mode` 会读取它并在回复中引用。用户很少直接调用，而是用名称来引导，例如「套用 prove it works，给我看真实输出」。输入 `/principle-<name>` 仍可按需加载。[指南第 8 页](../../docs/guide/08-principles.md) 列出了它们。

## 修复一次跑偏的运行

| 症状 | 修复 |
|---|---|
| 模式在几轮后不再生效 | 当初是按 Enter 启动的。改用 Custom Mode 启动，或每个任务都用 `/aegis-mode` 启动。 |
| 一个提问被当成了上一个任务的下一步 | 说「新任务」，或说明这一轮不需要该模式。 |
| 新的模型选择没有生效 | `/setup-aegis` 写入的规则只对新对话生效。开一个新对话。 |
| 运行成本超预期 | 见「完成初始配置」下的成本段落。 |
| 某个 skill 没有自动加载 | 只有 `/setup-aegis` 会从用户的话里加载。其他 skill 要么由用户主动输入，要么由 `/aegis-mode` 运行，而它不会跑遍所有 skill。 |
| 并行 agent 互相覆盖了对方的改动 | 给每个 agent 独立的 worktree，或以云 agent 运行，各得一台机器。 |
| 隔夜运行有进展却什么都没完成 | `/loop` 需要一个可判定成功或失败的检查，而不是一段时长。见 [指南第 7 页](../../docs/guide/07-overnight.md)。 |
| 回复仅凭构建通过就宣称成功 | 索取真实的命令、流程、存储值或 profile 输出。这就是 prove-it-works principle。 |

对于跑偏的运行，[`references/prompting.md`](references/prompting.md) 有一句话纠偏。[指南第 10 页](../../docs/guide/10-recipes-and-pitfalls.md) 有更多坑和值得照抄的配方。

## 把 aegis 改造成我自己的

- [`/automate-me`](../automate-me/SKILL.md) 依据用户自身历史起草一个个人模式 skill，与 `/aegis-mode` 配合使用。
- 会话结束后用 [`/reflect`](../reflect/SKILL.md) 把经验转成经用户批准的 skill 修改。
- `/aegis-mode write a skill for <workflow>` 运行创作 playbook。eval playbook 则以盲测方式检验 skill 改动。
- 行为异常的 skill 要在它自己的 PR 里修，不要夹在它出问题的功能改动里。

[指南第 9 页](../../docs/guide/09-make-it-yours.md) 覆盖以上各项。

## 回复

先给答案。至多给一条放在代码块中的示例提示词（合适时从 [`references/recipes.md`](references/recipes.md) 改写），然后给出该文件的链接。除非用户要完整地图，否则保持简短。
