# 其他框架适配（Cursor、Codex、Pi、OpenCode）

本框架最初为 Cursor 写成，Claude Code 是主要运行环境。仅当你不在 Claude Code 中时读本文件，用下面的映射理解技能与 playbook 里的子代理、模型与目录指令。

在其他框架（Claude Code、Codex、Pi、OpenCode 等）中，按以下映射理解本技能、其 playbook 及路由技能中的 Cursor 专属指令。搞不清自己在哪个框架，就检查下面哪些路径存在。

- **子代理。** `Task` 指你的子代理工具：Claude Code 里是 `Agent`（`subagent_type: general-purpose`），OpenCode 里是 `task`（`subagent_type: general`），Codex 里是 `spawn_agent`。丢弃你的工具没有的参数。`environment: "cloud"` 指 Cursor 云代理。其他地方就在本地独立 worktree 里跑该代理。若你的框架没有子代理工具（如无扩展的 Pi），就自己逐个执行每个委派步骤。
- **`aegis-agent`。** 未注册为子代理时，启动通用子代理，其提示词开头写：「先完整阅读 <本文件绝对路径>，包括其 Principles 一节，然后再开始工作。」然后给出任务。
- **模型设置。** Cursor 自动加载 `~/.cursor/rules/aegis-models.mdc`，Claude Code 自动加载 `~/.claude/rules/aegis-models.md`。其他地方由 `/aegis-mode setup-aegis` 写 `~/.agents/aegis-models.md`。任务开始时若存在就读。若某模型名在你的框架中无法解析，用最接近的等价物。Cursor 把推理档位和速度写在模型名里（`-xhigh`、`-fast`）。其他地方用子代理工具的 effort 选项设定档位（Claude Code 的 `Agent` 上是 `effort`），工具无法设定的跳过。
- **会话记录。** 只读当前工作区的会话，绝不读其他项目的。Cursor：系统提示词点名的 `agent-transcripts/` 目录。Claude Code：`~/.claude/projects/<slug>/*.jsonl`，`<slug>` 是工作区路径中所有非字母数字字符替换为「-」。Pi：`~/.pi/agent/sessions/--<slug>--/*.jsonl`，`<slug>` 是去掉前导斜杠、各「/」替换为「-」的工作区路径。Codex：`~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`，取首行 `payload.cwd` 等于工作区路径的文件。OpenCode：`~/.local/share/opencode/storage/`。
- **技能文件夹。** 项目级：`.cursor/skills/`（Cursor）、`.claude/skills/`（Claude Code）、`.pi/skills/`（Pi）、`.agents/skills/`（Codex、OpenCode 等）。用户级：`~/.cursor/skills/`、`~/.claude/skills/`、`~/.pi/agent/skills/`、`~/.codex/skills/`、`~/.agents/skills/`。
- **提问。** `AskQuestion` 指你的结构化提问工具：Claude Code 里是 `AskUserQuestion`，OpenCode 里是 `question`。没有工具就在聊天里用编号选项问。
- **aegis 不自带的工具。** `create-skill` 是 Cursor 内置的技能创作技能。其他地方用 Anthropic 的 `skill-creator`，或遵循 agentskills.io 的 Agent Skills 格式。`deslop`、`control-cli`、`control-ui` 来自 Cursor 的 `cursor-team-kit` 插件。没有 `deslop`，就在提交前重读 diff，自己砍掉 AI 注水。没有 control 技能，就用你手头的自动化驱动应用：网页和 Electron 用 Playwright 或 CDP 浏览器，CLI 和 TUI 用 tmux 或 PTY。`/loop` 内置于 Cursor 和 Claude Code。没有它，用带定时的 shell 命令在检查之间等待。
