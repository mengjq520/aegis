---
### Dev Hub delivery

**You own the hand-off. Deliver, read back, commit.**

Dev Hub 正式流程进入 REL-03「文档与交付」节点时，调用 `../../document-delivery/SKILL.md` 完成本阶段收尾。它按当前 Dev Hub 任务类型选择开发交付或设计交付：开发任务填写并回读交付字段、完成开发任务后调用 `../../git-commit/SKILL.md`；设计任务只有在前序 `design-plan-writeback` 已返回 `READY` 时，才按 Skill 的工时来源规则自动完成当前设计任务，不再询问是否继续。该路由只负责 REL-03，不改其他阶段、`flow-command` 或既有设计回填行为。

Order of work:

1. Print the anchor line. Apply **principle-scope-first**. A design task has no coding or PR step.
2. Development tasks: before `document-delivery`, run `/deslop` from `cursor-team-kit`, or without it reread the diff and cut slop. Then `git-commit` runs through `document-delivery`.
3. Design tasks: complete only if the earlier `design-plan-writeback` returned `READY`.
4. Opening a PR and Babysit run only when project conventions ask for them.
5. Exit with the delivery fields read back, labeled `[已核实]`.

**Reply:** the delivery fields after read-back, the commit or the task completion result, labeled with evidence.
---