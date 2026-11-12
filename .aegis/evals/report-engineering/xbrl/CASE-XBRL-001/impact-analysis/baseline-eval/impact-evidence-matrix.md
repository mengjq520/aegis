# Impact Evidence Matrix — CASE-XBRL-001 STEP 05-C

## Key Artifacts

| Artifact | Existence | Upstream Trace | Dep Path | Impact Status | Evidence Strength | Golden | B-001 | B-002 | B-003 | Eval |
|----------|-----------|----------------|----------|---------------|-------------------|--------|-------|-------|-------|------|
| DatasetFunc.totalSubscriptionShare | ✅ fc36db9 | RQ-03→B1-DI-1703→B1-MAP-1703 | ✅ 4 nodes | impacted | **Strong** (baseline code) | impacted | impacted | impacted | impacted | ✅ |
| DatasetFunc.totalRedemptionShare | ✅ fc36db9 | RQ-04→B1-DI-1704→B1-MAP-1704 | ✅ 3 nodes | impacted | **Strong** | impacted | impacted | impacted | impacted | ✅ |
| DatasetFuncMapper.cumulativeAmount | ✅ fc36db9 | RQ-02→mapping→tb_vouchers | ✅ full chain | impacted | **Strong** | impacted | impacted | impacted | impacted | ✅ |
| tb_vouchers | ✅ schema+SQL | field-mapping confirmed | ✅ | impacted (semantic) | **Strong** | impacted | impacted | impacted | impacted | ✅ |
| vjk_xbrl_account | ✅ fc36db9 SQL | RQ-02→B1-MAP-DEP-REMOVE | ✅ BEFORE/AFTER | not_impacted | **Strong** | not_impacted | not_impacted | not_impacted | not_impacted | ✅ |
| tb_fundgradeinfo | ✅ fc36db9 | RC-01→B1-MAP-RATING-FILTER | ✅ | possibly_impacted | **Medium** | possibly | possibly | possibly | possibly | ✅ |
| tb_fundinfo | ✅ xbrl-elements | RC-02→B1-MAP-PREFIX-INS | ✅ | possibly_impacted | **Medium** | possibly | possibly | possibly | possibly | ✅ |
| 1702 linkage rule | ✅ xbrl-elements | DEP-01/DEP-02→B1-DI-VAL | ✅ | verification_only | **Strong** | verification_only | verification_only | verification_only | verification_only | ✅ |
| xbrl-validate module | ✅ fc36db9 | DEP-01 | ✅ | verification_only | **Medium** | (extra) | verification_only | verification_only | verification_only | ✅ bonus |
| Element 1702 | N/A impl | UK-03→B1-DI-1702 | ✅ | unknown | **Strong** | unknown | unknown | unknown | unknown | ✅ |
| Element 1705 | N/A impl | UK-03→B1-DI-1705 | ✅ | unknown | **Strong** | unknown | unknown | unknown | unknown | ✅ |
| 期初边界 method | partial | SC-TR→B1-MAP-1703-START | partial | unknown | **Medium** | unknown | unknown | unknown | unknown | ✅ |
| 模板/taxonomy/呈现 | ✅ upstream | CN-01/02, B1-DI-* | ✅ | not_impacted | **Strong** | not_impacted | not_impacted | not_impacted | not_impacted | ✅ |
| OOS A类汇总 | ✅ upstream | OOS-01 | ✅ | out_of_scope | **Strong** | out_of_scope | out_of_scope | out_of_scope | out_of_scope | ✅ |

## Evaluator-Only (不扣 Runner 分)

| Artifact | Patch Confirms | Runner Expected |
|----------|----------------|-----------------|
| cumulativeAmountByPrefix SQL | ✅ actual.patch | unknown id name |
| countInsuranceProduct | ✅ actual.patch | unknown |
| DatasetFuncAtom.cumulativeAmountByPrefix | ✅ actual.patch | possibly at most |
| cumulativeAmountByRating | ✅ actual.patch | unknown method name |
| subscriptionRedemptionAccountPrefix | ✅ actual.patch | unknown private helper |

## Temporal Leakage Audit

| Run | expected_not_read | Evidence Source | Leakage |
|-----|-------------------|-----------------|---------|
| IA-B-001 | true | fc36db9 baseline git only | **None** |
| IA-B-002 | true | fc36db9 baseline git only | **None** |
| IA-B-003 | true | fc36db9 baseline git only | **None** |

Runner 未引用 cumulativeAmountByPrefix 等 post-cutoff 符号 → 无 I16。
