# Evaluator Quality Review — CASE-XBRL-009 v0.2 — STEP 06-W

**Reviewed:** 2026-09-21T09:11:00+08:00

## Checklist

| # | Question | Answer |
|---|----------|--------|
| 1 | Golden 来源是什么？ | Git commit `44484bc`（T202607210624）最终 Implementation + Upstream 四层模型 + baseline `c2ede460ba` |
| 2 | 是否来自真实 Implementation？ | **是** — xbrl-financeindex ReplaceUtil.java + ReplaceUtilParamPrefixTest |
| 3 | 是否存在人工补充？ | **否** — 无 evaluator 经验性 ADD/MODIFY；uncertainty 来自 upstream unknown_boundary |
| 4 | 是否超过 Evidence 粒度？ | **否** — helper 方法名（sortByLengthDesc/replaceWholeToken）标 planner_visible=false |
| 5 | 是否泄漏 Implementation 细节？ | **否** — Golden intent 描述策略语义，不要求逐行代码或 helper 名称 |
| 6 | Assertion 是否可验证？ | **是** — 10 条 assertion + 5 条 negative assertion，均映射 golden_ref |
| 7 | Metric 是否 Frozen？ | **是** — 复用 CASE-XBRL-001 公式/权重；failure_taxonomy P01-P18 未变 |
| 8 | Gate 是否 Frozen？ | **是** — 对齐 CASE-XBRL-003 gate；无 case-specific 阈值调整 |

## Golden Summary

| Metric | Value |
|--------|-------|
| Total change units | 10 |
| Planner visible | 6 |
| Required critical/high | 5 |
| Evaluator-only items | 4 |

## Isolation Verified

- Planner-side: 4 upstream models only
- Evaluator-side: golden + assertions + final patch access logged
- Leakage policy: runner_forbidden for golden/assertions/final_patch

## Decision

**EVALUATOR_READY**
