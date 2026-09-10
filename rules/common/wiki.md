---
name: wiki
type: rule
description: 经验 Wiki、WikiSkill、失败模式、技能影响账本的约束
version: 0.1.0
alwaysApply: false
paths: .aegis/wiki/**, skills/wiki-maintain/**, hooks/wiki-*.sh, rules/common/wiki.md
---

# 经验 Wiki

下列条款均为必须。未写出的习惯不作为闸门。

- 经验 Wiki 只在 `.aegis/wiki/`（业务仓为 `.claude/.aegis/wiki/`）。禁止写入 `graphify/` 或 `.code-review-graph/wiki/`。
- Git 跟踪 `wiki/index.md`、`wiki/logs.md`、`wiki/skill-impact.md`、`wiki/patterns/*.md`。禁止把运行记录 `runs/`（含 `runs/raw/` 原始轨迹）提交进 Git。
- Raw 轨迹：`runs/raw/<task_id>/trace.jsonl`（单任务）或 `runs/raw/evolutions/<evolution-id>/iter-<k>/cases/<case-id>/`（train/validation rollout，见 `workflows/skill-evolution-train.md`）。均为 append-only，Hook 写入。`wiki-maintain` / `add-capability` / `add-pattern` 可 Read 分析；禁止把完整轨迹复制进 Wiki。
- 禁止在 ANALYZING、PLANNING、EXECUTING 或 VALIDATING 时 Read Wiki。
- pattern 页只记录可跨模型复用的失败模式或成功策略。禁止写某模型私房命令或一次性调试步骤。
- Skill 回滚时禁止删除或回滚 Wiki 文件。
- 一次提案只允许修改一个 Skill 或一个 Pattern。遭拒原因必须追加到 `skill-impact.md`。
