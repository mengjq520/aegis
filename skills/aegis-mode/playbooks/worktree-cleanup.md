### Worktree and simulator cleanup（worktree 与模拟器清理）

1. 快照并审计。记录 `df -h /`，然后运行 `<aegis-mode 技能目录>/scripts/worktree-audit.sh [-b <pr-base-ref>] [repo-path]`（principle-build-the-lever）。不带 `-b` 时对照 `origin/HEAD` 检查 `MERGED`，所以当 PR 目标是其他分支时要传 `-b origin/<branch>`。它从 `git worktree list` 读路径，绝不手敲，因为手敲的 `myrepo-worktrees/x` 会漏掉位于 `.cursor/worktrees/myrepo/x` 的那一个（principle-encode-lessons-in-structure）。它按大小、年龄、合并状态、未提交工作、PR 状态和最近触碰它的会话对每个 worktree 分类，然后给出建议归桶。记录扫描很慢，放后台跑。
2. 归桶只是建议，不是许可。被钉住和活跃的会话才是真实产物（principle-prove-it-works）。从用户或侧边栏拿到该集合，逐一交叉核对每个候选。杠杆工具曾把用户钉住的 worktree 标成 `safe`，所以钉住的集合优先。
3. 删除前核实使用情况。对每个 `verify-recent-chat` 行，或任何你存疑的，扇出子代理读记录，报告该会话是否被钉住或在进行中、涉及哪些 worktree（principle-guard-the-context-window，记录量大）。被钉住的会话会经后台子代理把 arena 和复现树生成到相邻 worktree，这些即使从未出现在侧边栏也在使用中。按 Subagents 一节，为每个子代理选择合适的推理档位。
4. 不可逆损失前暂停。`wip:N` 是 N 处已跟踪的未提交编辑。先展示 diff 拿决策，因为干净的 worktree 可以从其分支恢复，未提交的工作则一去不返。`scratch:N` 是未跟踪的一次性文件，可以直接丢，但要列出文件名。按 Autonomy，干净、已合并且未在使用中的可直接处理；`wip` 和在使用中的暂停。
5. 清理已确认的集合。逐路径 `git worktree remove --force <path>`。目录因被忽略的构建产物残留时，`rm -rf` 后再 `git worktree prune`。分支引用会保留，所以不会丢任何提交。用 `df -h /` 和重新列表确认。
6. 模拟器与其他可回收项。模拟器通常是下一个最大的收益。`xcrun simctl --set testing delete all`（XCTestDevices 克隆）、`xcrun simctl delete unavailable`，以及 `xcrun simctl runtime list` 后用 `runtime delete <id>` 删旧运行时。需要时还有：Xcode 的 `DerivedData` 和 `iOS DeviceSupport`、`~/Library/Application Support/Cursor`（`state.vscdb.backup`，以及 `snapshots/roots/<root>`，其中以你曾作为工作区打开的文件夹命名的 `<root>` 会膨胀）、包管理器缓存（pnpm、uv、brew、yarn）。只清用户没说过要保留的缓存。

这是唯一一个会删除用户状态却没有代码评审兜底的 playbook，所以上面的门禁就是评审。

**回复：** 前后 `df -h /` 及回收空间、清理的 worktree、每个被拦下的 worktree 一行原因（被哪个会话占用，或未提交工作）。
