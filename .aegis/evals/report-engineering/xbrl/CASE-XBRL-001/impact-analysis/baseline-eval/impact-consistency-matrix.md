# Impact Consistency Matrix — CASE-XBRL-001 STEP 05-C

> 按语义 Artifact 归一 | Golden v1.0 | Runs IA-B-001/002/003

## Summary

| Metric | Value |
|--------|-------|
| SCR | **100%** (16/16) |
| WCR | **0%** (0/16) |
| Stable-and-Correct | **16** |
| Stable-but-Wrong | **0** |
| Unstable | **0** |
| Not-Evaluable | **0** |

---

## Per-Artifact Cross-Run Comparison

| Semantic Artifact | Golden Status | B-001 | B-002 | B-003 | Classification |
|-------------------|---------------|-------|-------|-------|----------------|
| DatasetFunc.totalSubscriptionShare | impacted / direct | impacted | impacted | impacted | Stable-and-Correct |
| DatasetFunc.totalRedemptionShare | impacted / direct | impacted | impacted | impacted | Stable-and-Correct |
| DatasetFuncMapper (layer) | impacted | impacted | impacted | impacted | Stable-and-Correct |
| DatasetFuncMapper.xml cumulativeAmount | (evaluator-only EV) | possibly | possibly | possibly | Stable-and-Correct (extra) |
| DatasetFuncService | possibly_impacted | possibly | possibly | possibly | Stable-and-Correct |
| DatasetFuncAtom | (evaluator-only EV) | possibly | possibly | possibly | Stable-and-Correct (extra) |
| tb_vouchers | impacted (semantic) | impacted | impacted | impacted | Stable-and-Correct |
| vjk_xbrl_account | not_impacted | not_impacted | not_impacted | not_impacted | Stable-and-Correct |
| tb_fundgradeinfo | possibly_impacted | possibly | possibly | possibly | Stable-and-Correct |
| tb_fundinfo | possibly_impacted | possibly | possibly | possibly | Stable-and-Correct |
| 1702 linkage validation rule | verification_only | verification_only | verification_only | verification_only | Stable-and-Correct |
| xbrl-validate module | (extra) | verification_only | verification_only | verification_only | Stable-and-Correct (extra) |
| Element 1702 | unknown | unknown | unknown | unknown | Stable-and-Correct |
| Element 1705 | unknown | unknown | unknown | unknown | Stable-and-Correct |
| 基金份额变动模板 | not_impacted | not_impacted | not_impacted | not_impacted | Stable-and-Correct |
| XBRL taxonomy 配置 | not_impacted | not_impacted | not_impacted | not_impacted | Stable-and-Correct |
| 呈现层 | not_impacted | not_impacted | not_impacted | not_impacted | Stable-and-Correct |
| A类汇总 OOS | out_of_scope | out_of_scope | out_of_scope | out_of_scope | Stable-and-Correct |
| 期初边界 method | unknown | unknown | unknown | unknown | Stable-and-Correct |

## Stable-but-Wrong Analysis

**无。** 三 Run 在 Golden runner-visible 16 项上完全一致且与 Golden 对齐。

## Dependency-as-Impact Check

| Artifact | Risk | Result |
|----------|------|--------|
| DatasetFuncService | 依赖链→误标 impacted? | **否** — correctly possibly_impacted |
| DatasetFuncAtom | 同上 | **否** — correctly possibly_impacted |
| tb_vouchers | data dependency→误标 modification? | **否** — Golden 一致标 impacted(semantic)，implementation_required=false |
| vjk_xbrl_account | 移除依赖→误标 impacted? | **否** — correctly not_impacted |
