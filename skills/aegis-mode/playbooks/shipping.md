### Shipping（落地发布）

仅执行本次明确授权的动作。未授权提交、推送、开 PR 或合并时跳过对应步骤及依赖动作，保留已有成果。

**你负责落地什么。独立验证每个 PR，从根起只落已验证的那段连续运行，然后不再碰这个栈。**

1. **先解析 forge，然后在其落地之前独立验证每个 PR。** 默认 GitHub CLI（`gh`）。若 `command -v origin` 成功且 Origin 能解析该仓库，所有 PR 操作改用 `origin pr`。否则留在 `gh` 并记录这一回退。绝不要求 Graphite（`gt`）。每个 PR 一个验证器，各自是一个在该 PR 自己 worktree 里的后台 `Agent` 子代理，用 Playwright／CDP 浏览器或 tmux／PTY 按用户的方式运行改动，父版本对照 head 版本，并在该 PR 上发布 `PASS`、`PASS+NOTES` 或 `FAIL`。只有非代码作者的代理给出的裁决才算数，因为作者验证的是自己以为在建的东西。绿色 CI 和赞同的机器人评审都不是裁决，两者都没有按用户的方式运行改动。
2. **只落以底部为根的连续已验证段。** 从最低的未合入 PR 往上走，停在第一个没有 `PASS` 或 `PASS+NOTES` 的 PR。它下面的 PR 构成这段运行，最上面的是天花板。已验证的 PR 若下方有未验证的，就等待，因为离了下面的代码它落不了。若某 PR 的分支既不包含也不依赖那段代码，它可以移到主干上单独落地。但它需要新裁决，因为旧裁决是在那段代码垫底时跑的，而主干没有那段代码。
3. **复查裁决是否仍描述当前代码。** 裁决覆盖一个 patch，而链式 rebase 会把上方每个 PR 移到新 SHA 却不让任何检查失败。信任旧裁决之前，把裁决时的 SHA 与当前 head 的 `git patch-id` 对比。补丁只在测试、文档或 lint 配置上有差异时，若 lane 所跑的内容在两个 SHA 上构建结果相同（噪声除外），其结论仍然成立。噪声是指同一裁决 SHA 两次构建之间也会出现的差异，或内嵌的提交 SHA。每类噪声要连同相关文件一并上报，便于读者复核判断。改动本身仍需新检查和评审，因为旧裁决从未见过它。没有构建产物的 lane（如 dev server）无法做此证明，必须重跑；其他发生漂移的也都要重新验证。
4. **自底向上，一次一个 PR。** 永远只合这段运行中最底部的未合入 PR，用 `origin pr merge <pr>` 或 `gh pr merge <pr> --squash`。Origin 上不带附加参数的命令会把你点名的那一个以及下方所有 PR 一起合入；GitHub 上 base 仍指向父分支的 PR 会合入父分支而非主干。回读 PR 确认结果（`origin pr view <pr>` 或 `gh pr view <pr> --json state,mergedAt,baseRefName`），因为合入命令可能在合并队列只是入队时就报告成功，而请求的 auto-merge 不等于已合入。已落地的 PR 应读到 merged、base 为主干，而非父分支。只有当 PR 的裁决覆盖其当前 head 时才挂 `--auto`（Origin 的 merge-when-ready 或 GitHub auto-merge），因为它落地的是当时就绪的任何 head。某次合入落地后，把 base 为被合分支的 PR 改指向主干（`origin pr edit <pr> --base <trunk>` 或 `gh pr edit <pr> --base <trunk>`），把其 patch 移到合并结果上，用 `--force-with-lease` 推送。裁决覆盖 patch 而非其提交，所以第 3 步的 patch-id 规则决定裁决能否延续。检查通过且裁决延续后合入它。
5. **落地期间别碰这个栈。** 第 4 步移动下一个 PR 是对分支或 base 的唯一改动，因为合入落地的是那一刻分支与 base 上的东西，无论有无裁决。GitHub 上，用 `/loop` 下运行 `scripts/watch-pr/watch-pr --queued-stack` 守望，直到它在天花板处报告 `COMPLETE`。把这段运行的 PR 编号自底向上放进 `--stack-prs`，每次重启守望器都传同一个列表。Origin 上，每次 `origin pr checks <pr> --watch` 返回时用 `origin pr view <pr> --checks` 重读当前 PR，直到天花板显示已合入。父 PR 合入后某个 base 移到主干是预期行为，不是需要修复的损坏。合入卡住时，先查明原因再动手。
6. **到天花板为止。** 延长这段运行需要新裁决，等于重新走一遍第 1 步。

**回复：** 已验证段及其天花板、每个 PR 的裁决及出具者、落了什么以及如何确认、下一处缺口需要什么。
