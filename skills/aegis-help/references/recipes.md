# 值得照抄的提示词

把真实的路径、skill 和完成判定替换到 `<...>` 占位处。口语化措辞即可。

## 理解

- `/aegis-mode 读一下 <thread>。用你自己的话、平实的语言复述底层问题。`
- `/aegis-mode in-your-own-words <又长又乱的需求>`
- `/aegis-mode sharpen <你即将发出的那条提示词>`
- `/aegis-mode 查一下为什么 <症状>。给我已知的事实、你用了哪些数据、以及你最好的几个假设。先别改任何代码。`
- `/aegis-mode 用 how 理解 <子系统>，再用 why 查清它最近为什么坏了。`
- `/aegis-mode recall 我上周在 <主题> 上的工作，然后读 <issue>。`
- `/aegis-mode teach 为什么你这样实现，而不是 <另一种方式>？你做了哪些取舍？`
- `/aegis-mode 接手这个分支。读决策日志，找出已完成的部分，然后继续。不要重做已完成的工作。`

## 实现

- Bug：`/aegis-mode <症状>。先复现，再修并验证。`
- 应用中的 bug：`/aegis-mode 用 verify-<app> 复现这个。如果能在 main 上复现，就修掉，并给我一段录屏作证。`
- 有廉价测试的 bug：`/aegis-mode 先复现 <bug>。如果有廉价的测试路径，就用 tdd。然后修并重跑。`
- 功能：`/aegis-mode 加上 <行为>。<现有输出> 保持逐字节一致。两者都要验证。`
- 重构：`/aegis-mode 把 <代码> 挪进一个模块，行为零变更。先记录当前输出，再证明改动后不变。`
- 性能：`/aegis-mode <操作> 在 <fixture> 上耗时 <time>。追踪它，修掉实测到的成因，给我看改动前后。`

## 设计与计划

- `/aegis-mode 为 <功能> 做几个原型方案。截图或录屏给我对比。`
- `/aegis-mode 我们要做 <功能>。先用 architect 定架构，用原型回答悬而未决的问题。动手前让我先审。`
- `/aegis-mode 先写一份我该怎么用 <新包> 的教程，再用 teach 说明它为什么强过现有的那个。`
- `/aegis-mode 让 arena 对本对话和我们的方案给一份第二意见。`
- `/aegis-mode 把这个设计转成计划。小而可验证的 PR，每个都带自己的验证步骤。`
- `/aegis-mode 规划 <库> 迁移到 <目标>。小而可验证的 PR。结果必须与原来完全一致，连 bug 都要一致。`

## 评审与交付

- `/aegis-mode interrogate 整个分支，但要带质疑。先别改任何东西。除非是真 bug 或回归，不要挑刺。` 也读一下 Dropped 列表。
- `/aegis-mode create-formal-verification-skill 证明 <性质> 在 <模块> 中成立，即使 <步骤> 交错或重试。` 该代码合并或重构之后：`/aegis-mode maintain-formal-verification-skill`。
- `/aegis-mode swarm 用各自的检查脚本核对 <目录> 下的每个包。一个包一个 worker。出一份报告。`
- `/aegis-mode 开 PR。提交小而有序，证据写在描述里。`
- `/aegis-mode 照看这个 PR，把它推到绿灯。` 只看状态：`/aegis-mode 查一下 PR <编号>，还有什么悬着没办的？`
- `/aegis-mode 把这批堆叠 PR 落地。`

## 离开与回归

- `/aegis-mode 我去睡了。在基于 <基线> 的新 worktree 里完成 <目标>。完成的标准是 <检查>。保留决策日志。提交前不用问我。/loop 直到完成。如果几个小时后确实卡住了，就停下来写清原因。`
- `/aegis-mode show-me-your-work 补一下你昨晚都干了什么。` 先读它的 Attention 一节。
- `/aegis-mode ketchup` 补上本对话自你上次发言以来的进展，并列出每一项等你决定的事项。
- `/aegis-mode 对这条队列开全自动驾驶。每一项互相独立。`
- `/aegis-mode 自动驾驶这些改动，但别合并。我来落地。`
- `/aegis-mode reflect 记下我们学到的东西，避免下次重蹈覆辙。` 只批准会改变未来决策的修改。
- `/aegis-mode bro` 用平实语言复述上一条回复。
