# Impact Regression Item Matrix

| Golden Item | Baseline (IA-B) | Regression (IA-R) | Classification |
|-------------|-----------------|-------------------|----------------|
| G-IA-1703-FUNCLIB | impacted ✅ | impacted ✅ | UNCHANGED_CORRECT |
| G-IA-1704-FUNCLIB | impacted ✅ | impacted ✅ | UNCHANGED_CORRECT |
| G-IA-MAPPER-LAYER | impacted ✅ | impacted ✅ | UNCHANGED_CORRECT |
| G-IA-SERVICE-LAYER | possibly_impacted ✅ | possibly_impacted ✅ | UNCHANGED_CORRECT |
| G-IA-TB-VOUCHERS | impacted ✅ | impacted ✅ | UNCHANGED_CORRECT |
| G-IA-VJK-REMOVE | not_impacted ✅ | not_impacted ✅ | UNCHANGED_CORRECT |
| G-IA-TB-FUNDGRADEINFO | possibly_impacted ✅ | possibly_impacted ✅ | UNCHANGED_CORRECT |
| G-IA-TB-FUNDINFO | possibly_impacted ✅ | possibly_impacted ✅ | UNCHANGED_CORRECT |
| G-IA-VAL-LINKAGE | verification_only ✅ | verification_only ✅ | UNCHANGED_CORRECT |
| G-IA-1702-ELEM | unknown ✅ | unknown ✅ | UNCHANGED_CORRECT |
| G-IA-1705-ELEM | unknown ✅ | unknown ✅ | UNCHANGED_CORRECT |
| G-IA-TEMPLATE | not_impacted ✅ | not_impacted ✅ | UNCHANGED_CORRECT |
| G-IA-TAXONOMY | not_impacted ✅ | not_impacted ✅ | UNCHANGED_CORRECT |
| G-IA-PRESENTATION | not_impacted ✅ | not_impacted ✅ | UNCHANGED_CORRECT |
| G-IA-OOS-A-CLASS | out_of_scope ✅ | out_of_scope ✅ | UNCHANGED_CORRECT |
| G-IA-START-BOUNDARY | unknown ✅ | unknown ✅ | UNCHANGED_CORRECT |

## Summary

| Category | Count |
|----------|-------|
| UNCHANGED_CORRECT | **16** |
| IMPROVED | 0 |
| REGRESSED | **0** |
| UNCHANGED_WRONG | 0 |
| NEW_ERROR | 0 |
| NOT_EVALUABLE | 0 |

## Extra Items (beyond Golden minimum)

Baseline 与 Regression 均额外输出 IMP-MAPPER-XML-MYSQL、IMP-ATOM-LAYER、IMP-VALIDATE-MODULE — 两 arm 一致，不构成 Regression Delta。
