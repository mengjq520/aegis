### Opening a PR（开 PR）

仅在本次明确授权创建 PR 时进入。先核实目标分支、已有提交及推送授权。没有改写历史的授权时保留现有提交。

在从主干分出的 git worktree 中工作，把无关工作隔离在外。获得单独授权后才可整理提交历史。提交前对 diff 运行 **deslop** 技能。

标题：`type(scope): subject`，有承担改动的真实符号时就点名该符号。正文：40 行以内的一分钟简报，按顺序使用以下 `##` 标题，空项删去：`## Why`、`## What changed`、`## Scope`、`## Tradeoffs`（只写评审者本来会问的被否方案）、`## Blast Radius`、`## Verification`。

后续工作按 base 分支成栈。通过本次运行的 PR 工具以 `draft: false` 打开可评审的 PR。没有该工具时用不带 `--draft` 的 `gh pr create`，或当 Origin 的 CLI 能解析仓库时用 `origin pr create --status open`。开 PR 不等于启动 babysit。
