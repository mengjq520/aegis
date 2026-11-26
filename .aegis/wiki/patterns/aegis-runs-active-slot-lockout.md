# aegis-runs-active-slot-lockout

- 症状: 业务文件写入或 `git commit` 被 Hook 拒绝，提示「开发计划尚未确认」或「检测到多条运行记录，无法唯一确定当前任务」，但当前任务的计划其实已获用户显式确认。表现为「明明确认过却写不进去」。
- 根因: `.claude/.aegis/runs/` 的「活动记录」是全局单例，两个 Hook（`pre-plan-write-guard.sh`、`pre-commit-task.sh`）都按同一套规则选记录，存在两条锁死路径：
  1. **单条陈旧记录占位**：目录下只有一条记录、且它的「任务状态」停在非 in-progress 的终止/挂起态（如 P0 阻断的 PLANNING、或人为标的 BLOCKED），Hook 走 `records.count == 1` 分支**无条件选中**它，其闸门全为 pending → 拒绝一切业务写入。
  2. **零 in-progress 记录**：记录数为 2+ 且**没有任何一条**命中 in-progress 正则时，选不出唯一候选，Hook 落到「多条运行记录」拒绝分支 → 同样全拒。典型触发：把刚完成的记录改成 COMPLETED，而另一条又停在 BLOCKED。
- 已验证做法:
  1. 先 `ls .claude/.aegis/runs/*.md` 数记录数，再逐条看「任务状态」行，判断落在上面哪条路径。
  2. **不要凭肉眼写简化正则自检**。把真实 JSON 喂给真实 Hook 才作数：
     ```bash
     echo '{"tool_input":{"file_path":"/tmp/x.txt"}}' \
       | CLAUDE_PROJECT_DIR="$PWD/.claude" bash .claude/hooks/pre-plan-write-guard.sh
     echo '{"tool_input":{"command":"sh .claude/skills/git-commit/script/git-commit.sh -f /tmp/m.txt"}}' \
       | CLAUDE_PROJECT_DIR="$PWD/.claude" bash .claude/hooks/pre-commit-task.sh
     ```
     退出 0 **且无 deny 输出**才算真放行（Hook 用 deny 响应而非非零退出码）。
  3. 本次任务的记录文件路径 `.claude/.aegis/runs/<id>.md` 命中 Write 门禁的低风险白名单（`"$FRAMEWORK_DIR"/.aegis/*`），**不受计划闸门拦截**，可以先落地骨架再逐项补闸门。
  4. 从建记录到提交，**本记录须保持 in-progress**（如 EXECUTING）；提交成功后再改 COMPLETED。否则会掉进「零 in-progress」拒绝分支。
  5. 闸门关键字有表格填充陷阱：「验证结果 \| done」这类正则要求**恰好一个空格**，被 markdown formatter 对齐填充成多空格后即不匹配。改用带 `.*` 的兜底分支（如把「审查结果：通过」独立成行）最稳。
  6. 处置**他人**的陈旧记录前必须先问用户；Hook 自身提示已允许把非当前任务「归档为 done/blocked/FAILED」，这是框架认可的出局方式。
  7. 变更契约里的 P0 行必须留空——审查表里任何非空的 P0 单元格都会把 `p0_count` 抬到 1，进而要求「P0已确认放行 | done」，凭空制造一道闸门。
- 已拒绝做法: 直接 `git commit`（被 bash-guard 拦）；**在 worktree 里提交以绕开主仓 runs 闸门**（cwd 变化使 `git rev-parse --show-toplevel` 指向 worktree，Hook 找不到 runs 目录而静默放行——属实打实的 Gate bypass，已明确放弃）；擅自删除或改写他人的运行记录；用简化正则自检通过就宣称闸门通过。
- 适用条件: 任何 Aegis 业务仓。尤其在同一 worktree 上连续处理多个任务、或上一条任务因 P0 / 等待人工而中断时高发。
- 证据: `.aegis/runs/sync-202608311353.md`（本次建记录并逐闸门过关）、`.aegis/runs/T202609100582-1.md`（P0 阻断后被标 BLOCKED 让出活动位）
- 对应 Skill: 无（属框架运行机制，非业务能力）
