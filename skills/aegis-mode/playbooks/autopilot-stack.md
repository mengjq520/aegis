### Autopilot-stack（自动驾驶串栈）

仅执行本次明确授权的动作。未授权提交、推送、开 PR 或合并时跳过对应步骤及依赖动作，保留已有成果。

执行 Autopilot-full playbook，但不合入。

1. **以「验证完成」代替第 5 步作为终点。** 每个 PR 在其当前 head 上验证并全绿时停止，然后把 PR 交给操作者。交接之后，没有操作者放行谁都不许推送。每个 loop tick 的提示词都点名本文件，让每个 tick 都看到不合入规则。
2. **只有当 PR 建立在另一个 PR 之上时才成栈。** 这是第 3 步的唯一例外。按 `playbooks/opening-a-pr.md`，把 PR 的 base 设为另一个 PR 的分支而非主干。第 2 步「rebase 到主干」改为：每个 PR rebase 到其父 PR 的分支，栈根 rebase 到主干。下方 PR 出现新 head 时重排其上方的 PR，重排后 `git patch-id` 未变的 PR 保留其裁决。

**回复：** 列出每个 PR 及其裁决，代替「合入了什么」。
