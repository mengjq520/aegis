---
### Dev Hub delivery

**You own the hand-off. Deliver, read back, commit.**

开发任务在 REL-03 调用 `../../document-delivery/SKILL.md` 回填交付字段、完成任务并调用 `../../git-commit/SKILL.md`。设计任务在方案设计阶段已按 **Dev Hub design** 完成方案回填、关闭、工时登记核验与 MCP 开发建单；REL-03 核对这些回执，缺失时返回设计流程恢复，不能重复关闭或记账。

Order of work:

1. Print the anchor line. Apply **principle-scope-first**. A design task has no coding or PR step.
2. Development tasks: before `document-delivery`, run `/deslop` from `cursor-team-kit`, or without it reread the diff and cut slop. `document-delivery` then calls `git-commit` after delivery fields and the actual change scope are verified. A Dev Hub task-close failure is reported separately and does not by itself skip the authorized code commit.
3. Design tasks: reconcile the design-stage completion, workload and development-task creation receipts. If already completed, do not repeat completion or workload registration. Recover missing steps through Dev Hub design in the order write-back → close → verify/register workload → MCP create_task.
4. Opening a PR and Babysit run only when project conventions ask for them.
5. Exit with the delivery fields read back, labeled `[已核实]`.

**Reply:** the delivery fields after read-back, the commit or the task completion result, labeled with evidence.
---
