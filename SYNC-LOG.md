# 同步日志

每次对照 [`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack) 的检查，最新的在前。上游没有变化的检查也记一条。

| 日期 | 上游 | 结果 |
|---|---|---|
| 2026-12-13 | 本地改造 | 非上游同步。路由 `aegis-mode/SKILL.md` 增加「领域」原则分组、扩展清单「何时使用」、平台写入视同不可逆；`aegis-help` 去除 6 个失效 docs 链接；`one-source` 并入 `authority-order`，`design-depth` 降为 reference，新增 3 条领域原则；5 份领域清单改为一步一动作。 |
| 2026-11-25 | 0.15.48 | pstack 无变化。上游仓库 HEAD 为 `41e4009`。没有新 issue 或 PR。#25 自我方请求提供精简版本以来已五天无回复。#18 仍是草稿（自 2026-11-11 起无动静）。我方关注的上游 PR 均仍处于打开状态。 |
| 2026-11-24 | 0.15.48 | pstack 无变化。上游仓库 HEAD 为 `ca782ed`。没有新 issue 或 PR。#25 自我方请求提供精简版本以来已四天无回复。#18 仍是草稿。我方关注的上游 PR 均仍处于打开状态。 |
| 2026-11-23 | 0.15.48 | 今日第二次检查。pstack 无变化。上游仓库 HEAD 为 `96af3b7`，与上次同步相同。没有新 issue 或 PR。#25 自我方请求提供精简版本以来无回复。#18 仍是草稿。我方关注的上游 PR 均仍处于打开状态。 |
| 2026-11-23 | 0.15.48 @ `9e278fe` | 已同步 0.15.47 和 0.15.48。新 skill `reframe` 教你所学领域的专家术语，再用这些词重写你的描述。它也被加进了 poteto-help 和 poteto-mode 指南。合并干净，没有出现 Cursor 专有的措辞。在 README 的独立 skill 清单中加了 `reframe`（它不调用其他 skill），`codex-policy.py` 为它生成了对应的 Codex 文件（现在共有 58 个仅显式调用的 skill）。skills CLI 找到 59 个 skill。没有新 issue 或 PR。#25 自我方请求提供精简版本以来无回复。#18 仍是草稿。 |
| 2026-11-23 | 0.15.46 | pstack 无变化。上游仓库 HEAD 为 `7a58391`。新 issue #26（SamuelZ12）：Codex 忽略 `disable-model-invocation: true`，导致 57 个仅显式调用的 skill 全部进入 Codex 的启动提示。它请求镜像为这些 skill 添加带 `allow_implicit_invocation: false` 的 `agents/openai.yaml`。已跟进：`mirror-assets/codex-policy.py` 会为全部 57 个标记的 skill 写出该文件，并且在 MIRROR.md 中成为一步同步操作，README 镜像一节也加了一行说明。已在 Codex 0.165 上验证：带该文件的 skill 会离开启动提示，不带该文件的仍留在其中。#25 自我方请求提供精简版本以来无回复。#18 仍是草稿。 |
| 2026-11-20 | 0.15.46 | 今日第二次检查。pstack 无变化。上游仓库 HEAD 为 `aaeb0ea`。没有新 issue 或 PR。#25 自我方请求提供精简版本以来无回复，也无新提交。#18 仍是草稿。上游 cursor/plugins#1194（#24 修复的来源）仍处于打开状态。 |
| 2026-11-20 | 0.15.46 @ `0b46ec3` | 已同步 0.15.45 和 0.15.46。Gemini 面板席位现在运行在 `gemini-4-neon-xhigh`（arena、poteto-mode、setup-pstack、Claude Code harness 文档）。上游修复了 statechart 在 Windows 上的问题（cursor/plugins#1292），因此镜像去掉了自己的 #17 补丁，直接采用上游原文件。从 README 修复清单中移除了 #17 那行。README 镜像一节的其余部分不变。statechart 测试：与之前相同的 10 个失败，全部来自本机环境。上游新增的 Windows 行尾测试通过。以社区修复的形式合并了 #24（watch-pr fork 与控制字符修复，Cursor 打开的 cursor/plugins#1194 原样应用，56 个测试通过），并在 README 中加了对应说明。已向 #25（Devin 支持）请求提供精简版本：`docs/harness/devin.md` 加上 poteto-mode Harness 一节的一行。#18 仍是草稿。 |
| 2026-11-19 | 0.15.44 @ `e58dd04` | 已同步。上游在 arena、poteto-mode、setup-pstack、README 和 Claude Code harness 文档中，把 Gemini 面板席位从 Gemini 4 Carbon 换成了 Gemini 4 Neon。采用了新的模型名称，以及 setup-pstack 中替换旧 Gemini 面板条目那一步，并按镜像其余部分的写法表述为「配置文件」。README 镜像一节不变。此处没有新 issue 或 PR。#18 仍是草稿。上游新 PR cursor/plugins#1287 修复了 #17 的 CRLF 部分。镜像已包含该修复。 |
| 2026-11-18 | 0.15.43 | 今日第二次检查。pstack 无变化。上游仓库 HEAD 为 `35a9094`。没有新 issue 或 PR。#18 仍是草稿。#17 没有新回复。上游 PR cursor/plugins#1147、#1151、#848 和 #1234 仍处于打开状态。 |
| 2026-11-18 | 0.15.43 | pstack 无变化。上游仓库 HEAD 为 `93b916d`。新 PR #23 增加了四个新 skill（bet-* 与 bookie），等待决策。它的作者自行开启并关闭了 #21 和 #22。#18 仍是草稿。#17 没有新回复。 |
| 2026-11-17 | 0.15.43 @ `e1cc031` | 已同步。更短的 skill 文本、为 poteto-mode 启动的 agent 新增的 `worker.md`，以及上限为 xhigh 的 Opus 优先路由。上游删除了 Orchestrate playbook、`check-plan`，以及 architect 和 reflect 的参考文件，因此镜像撤掉了对它们的修改。保留 #14 和 #17 的修复。更新了 README 安装表：`why` 和 `architect` 不再需要 `how`。 |
| 2026-11-16 | 0.15.42 | pstack 无变化。上游仓库 HEAD 为 `b63c29f`。#18 仍是草稿。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-15 | 0.15.42 @ `bf0c7cd` | 已同步。新的默认模型（Fable 5.2、Opus 5.5、Gemini 4 Carbon）。`how` 和 `why` 现在各自只有一个文件。Statechart 对 SANY 错误的报告更好了。上游现在为任意未知模型前缀分配独立的模型族，因此镜像中来自 #19 的 `gpt-*` 那一行被撤掉，改用上游的写法。保留 #14 和 #17 的修复。本机上有 10 个 statechart 测试失败，纯上游同样如此。 |
| 2026-11-14 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `3dbd22f`。关闭了 PR #20，其作者在上游以 cursor/plugins#1234 重新开启。#18 仍是草稿。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-13 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `3dbd22f`。新 PR #20（`unslop` 风格规则），等待决策。#18 仍是草稿。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-11 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `5866df5`。新 issue #19（Arena 没有 GPT 模型族）和新草稿 PR #18（`watch-pr` 在 GitHub 计算可合并状态期间等待），两者都在等待决策。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-10 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `de8ee15`。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-09 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `236e548`。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。另外，赞助卡片改用新的玻璃质感 Plannotator 图标（0b239bb）。 |
| 2026-11-08 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `6b03002`，与上次检查相同。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-07 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `6b03002`。#17 没有新回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-06 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `2776ddd`。#17 仍未收到报告者回复。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-05 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `2776ddd`。修复了 #17 补丁中的一个缺口：每个分块的最后一行仍带着 `\r`。cursor/plugins#1147 仍处于打开状态。 |
| 2026-11-04 | 0.15.36 | 第二次检查：pstack 无变化。上游仓库 HEAD 为 `bb68f23`。继续携带 #17 的 Windows 补丁（06572d2），#17 因第 4、5 项仍保持打开。cursor/plugins#1147 和 #1151 仍处于打开状态。 |
| 2026-11-04 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `bb68f23`。新 issue #17：statechart 在 Windows 上失败。上游在 cursor/plugins#1170 追踪该问题，修复 PR #1147 处于打开状态。 |
| 2026-11-03 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `ae5650f`。 |
| 2026-11-02 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `ae5650f`。 |
| 2026-11-01 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `ae5650f`。 |
| 2026-10-31 | 0.15.36 | pstack 无变化。上游仓库 HEAD 为 `4dd1d05`。 |
| 2026-10-29 | 0.15.36 | pstack 无变化。拉取了在 GitHub 上做的 README 修改。 |
| 2026-10-28 | 0.15.36 @ `0f77cd5` | 已同步。上游删除了 orch 脚本并让 Orchestrate 变为 agentic，因此 #15 中的 `--base` 修复被撤掉。Interrogate 现在通过 Arena 运行。 |
| 2026-10-27 | 0.15.34 @ `519d36a` | 已同步。Statechart 重写为 TypeScript 编译器。 |
| 2026-10-25 | 0.15.32 | pstack 无变化。 |
| 2026-10-24 | 0.15.32 | pstack 无变化。 |
| 2026-10-23 | 0.15.32 @ `e73df47` | 已同步。 |
| 2026-10-19 | 0.15.28 @ `d457567` | 已同步。 |
| 2026-10-15 | 0.15.25 @ `e5136d8` | 已同步。 |
| 2026-10-13 | 0.15.23 @ `837067b` | 已同步。 |
| 2026-10-12 | 0.15.20 @ `1b6d44f` | 已同步。 |
| 2026-10-07 | 0.15.15 @ `ccb5507` | 已同步。 |
| 2026-10-04 | 0.15.9 @ `e43c7ee` | 已同步。 |
