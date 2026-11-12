# CASE-XBRL-002 Implementation Planning Generalization Prep (STEP 06-D)

## 状态

**STEP_06D_STATUS: READY**

**NEXT: RUN_IMPLEMENTATION_PLANNING_GENERALIZATION**

本目录完成 Generalization Experiment 冻结准备；**未运行** IP-G-001/002/003。

## 目的

验证 CASE-XBRL-001 上 `NO_SKILL_NEEDED` 的 Planning Capability（Model + Contract + Schema + Evidence Rules）在 CASE-XBRL-002（ADD 型）上是否仍可正确规划。

## Case 身份

| 项 | 值 |
|---|---|
| Development Case | CASE-XBRL-001 |
| Generalization Case | CASE-XBRL-002 |
| Planning Skill | **未加载**（禁止创建 xbrl-implementation-planning Skill） |
| Contamination | **无** Planning-specific contamination |

## Upstream（ACCEPTED）

| Artifact | Run | Hash (sha256 prefix) |
|---|---|---|
| requirement-model | GEN-S-001 | `8dcf5cc2…` |
| report-diff | DIFF-G-001 | `93597b16…` |
| field-mapping | MAP-G-001 | `7db8da13…` |
| impact-analysis | IA-I-001 | `9cf5211f…` |

Planning Runner **只消费** accepted impact-analysis.yaml，**不得**重新做 Impact Analysis。

## Temporal Cutoff

- **before_commit:** `4a199b4848c6724d1857824a0fcb3f9155dc3cae`
- **after_commit (forbidden):** `8344d01e4b1f0ee36ac4cd035c9a95a4da2f4205`

## Golden Summary

| 指标 | 值 |
|---|---|
| Total Change Units | 27 |
| planner_visible | 21 |
| planner_visible:false | 6 |
| MODIFY | 5 (planner) + 1 (evaluator) = 6 |
| CONFIGURE | 3 (planner) + 3 (evaluator) = 6 |
| ADD | 2 (evaluator-only) |
| VERIFY_ONLY | 6 |
| UNKNOWN | 6 |
| NO_CHANGE | 1 |
| Ordering Relations | 11 |
| Verification Items | 17 |
| Rollback/Risk Items | 14 |

## Generalization Gate（独立冻结）

- Average ≥ 90
- IPAR/IPCR ≥ 90%
- FAR ≤ 5%
- WCR = 0, HCR = 0, SBR = 0
- Critical Failure = 0

IPGG（diagnostic only）= CASE-001 baseline avg (99.0) − CASE-002 generalization avg

## Context Isolation

```
Prep Context (本阶段) → Golden Builder / Experiment Design → STOP
════════════════ HARD ISOLATION ════════════════
Fresh Runner → IP-G-001 / IP-G-002 / IP-G-003
Fresh Evaluator → Generalization Evaluator
```

## 文件清单

| 文件 | 用途 |
|---|---|
| planning-generalization-contamination-review.yaml | Planning-specific 污染审查 |
| planning-temporal-cutoff.yaml | Planning 时间边界 |
| generalization-experiment.yaml | 实验清单 |
| generalization-runner-prompt.md | Runner Prompt 冻结 |
| generalization-gate.yaml | Generalization Gate |
| generalization-leakage-policy.yaml | 泄漏策略 |
| golden-revision-policy.yaml | Golden 修订策略 |
| planning-capability-coverage-plan.yaml | 能力覆盖计划 |
| freeze-manifest.yaml | 冻结哈希清单 |
| evaluator-assets/golden-implementation-plan.yaml | Planning Golden |
| evaluator-assets/assertions.yaml | 断言 |
| evaluator-assets/eval-spec.yaml | 评估规格 |

## 禁止事项

- 运行 IP-G-001/002/003
- 创建 Planning Skill
- 修改 CASE-001 Baseline 资产
- 修改 Metrics / Failure Taxonomy
- 修改业务代码
