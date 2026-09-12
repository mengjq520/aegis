---
name: wiki
type: rule
description: 经验 Wiki、WikiSkill、失败模式、技能影响账本的约束
version: 0.1.0
alwaysApply: false
paths: .aegis/wiki/**, skills/wiki-maintain/**, hooks/pre-tool.sh, rules/common/wiki.md
---

# 经验 Wiki

下列条款均为必须。未写出的习惯不作为闸门。

- 经验 Wiki 只在 `.aegis/wiki/`（业务仓为 `.claude/.aegis/wiki/`）。禁止写入 `graphify/` 或 `.code-review-graph/wiki/`。
- 写 `patterns/` 与 `index.md` 的唯一入口是 `wiki-maintain`。禁止进化脚本从评测 outcome 另编 pattern 页。闭环只只读快照。
- Git 跟踪 `wiki/index.md`、`wiki/logs.md`、`wiki/skill-impact.md`、`wiki/patterns/*.md`。禁止把运行记录 `runs/`（含 `runs/raw/` 原始轨迹）提交进 Git。
- Raw 轨迹：`runs/raw/<task_id>/trace.jsonl`（单任务）或 `runs/raw/evolutions/<evolution-id>/iter-<k>/cases/<case-id>/`（train/validation rollout，见 `workflows/skill-evolve.yml`）。均为 append-only，Hook 写入。`wiki-maintain` / `add-capability` / `add-pattern` 可 Read 分析；禁止把完整轨迹复制进 Wiki。
- 禁止在 ANALYZING、PLANNING、EXECUTING 或 VALIDATING 时 Read Wiki。
- pattern 页只记录可跨模型复用的失败模式或成功策略。禁止写某模型私房命令或一次性调试步骤。
- Skill 回滚时禁止删除或回滚 Wiki 文件。
- 一次提案只允许修改一个 Skill 或一个 Pattern。遭拒原因必须追加到 `skill-impact.md`。
- pattern 页必须有：来源、适用条件、关联能力、证据标识、状态、失效条件。`status` 为 `expired` 或 `conflicted` 时禁止当作有效经验，必须先提示。
- raw / evaluation 产物默认 gitignore；保留期限覆盖报告审计和回滚。Wiki 只存证据标识与 hash，禁止因本地清理导致引用无法核验却仍当有效。
- `knowledge/`、Graphify 社区 wiki 与经验 Wiki 不是同一权威。未经本轮证据复核的历史项不得写成已修复或仍缺失。
