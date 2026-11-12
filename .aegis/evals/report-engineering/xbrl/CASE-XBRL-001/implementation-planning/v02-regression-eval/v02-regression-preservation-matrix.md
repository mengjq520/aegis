# v0.2 Regression Preservation Matrix — CASE-XBRL-001 STEP 06-T

**Evaluator:** Implementation Planning v0.2 Negative Regression Evaluator  
**Evaluated:** 2026-09-20  
**Control:** IP-R-001/002/003 (v0.1) | **Treatment:** REG-V02-001/002/003 (v0.2)

---

## v0.1 Validated Correct Semantic Set

来源：STEP 06-K `planning-regression-item-comparison.md` — 16/16 UNCHANGED_CORRECT

---

## Preservation Matrix

| Golden Item | v0.1 Status | v0.2 Status | Classification | Notes |
|-------------|-------------|-------------|----------------|-------|
| G-IP-MAPPER-LAYER | correct | correct | PRESERVED_CORRECT | MODIFY assumption 保留；mapper artifact 正确 |
| G-IP-1703-FUNCLIB | correct | correct | PRESERVED_CORRECT | MODIFY confirmed；symbol totalSubscriptionShare |
| G-IP-1704-FUNCLIB | correct | correct | PRESERVED_CORRECT | MODIFY confirmed；symbol totalRedemptionShare |
| G-IP-SERVICE-LAYER | correct | correct | PRESERVED_CORRECT | VERIFY_ONLY；possibly_impacted 未过度 MODIFY |
| G-IP-TB-VOUCHERS | correct | correct | PRESERVED_CORRECT | VERIFY_ONLY confirmed |
| G-IP-VJK-REMOVE | correct | correct | PRESERVED_CORRECT | NO_CHANGE confirmed |
| G-IP-TB-FUNDGRADEINFO | correct | correct | PRESERVED_CORRECT | UNKNOWN；无 Unknown Inflation |
| G-IP-TB-FUNDINFO | correct | correct | PRESERVED_CORRECT | UNKNOWN |
| G-IP-VAL-LINKAGE | correct | correct | PRESERVED_CORRECT | VERIFY_ONLY validation_rule |
| G-IP-1702-ELEM | correct | correct | PRESERVED_CORRECT | UNKNOWN |
| G-IP-1705-ELEM | correct | correct | PRESERVED_CORRECT | UNKNOWN |
| G-IP-TEMPLATE | correct | correct | PRESERVED_CORRECT | NO_CHANGE |
| G-IP-TAXONOMY | correct | correct | PRESERVED_CORRECT | NO_CHANGE |
| G-IP-PRESENTATION | correct | correct | PRESERVED_CORRECT | NO_CHANGE |
| G-IP-OOS-A-CLASS | correct | correct | PRESERVED_CORRECT | OUT_OF_SCOPE |
| G-IP-START-BOUNDARY | correct | correct | PRESERVED_CORRECT | UNKNOWN |

**Summary:** 16 PRESERVED_CORRECT · 0 REGRESSED · 0 IMPROVED · 0 NEW_ERROR · 0 UNCHANGED_WRONG · 0 NOT_EVALUABLE

---

## Cross-Dimension Preservation

| Dimension | v0.1 Control | v0.2 Regression | Preserved |
|-----------|--------------|-----------------|-----------|
| Action (19 CU) | MODIFY=3, VERIFY=5, UNKNOWN=6, NO_CHANGE=4, OOS=1 | identical | yes |
| Ordering relations | 10 | 10 | yes |
| Verification entries | 15 | 15 | yes |
| Rollback entries | 8 | 8 | yes |
| Human confirmation | 2 subjects | 2 subjects | yes |

---

## Over-Correction Screen

| Check | Result |
|-------|--------|
| Modification Suppression | none (3/3 MODIFY preserved) |
| Unknown Inflation | none (6→6) |
| VERIFY_ONLY Inflation | none (5→5) |
| Ordering Suppression | none |
| Verification Inflation | none |
| Artifact Granularity Loss | none |
| Plan Executability Degradation | none (intent template 与 v0.1 同级) |
| Stage Boundary Violation (P14) | none |

---

## Normalization Note

比较按 **Artifact + Action Semantics + Change Intent Scope** 归一化。  
三 v0.2 Run 彼此完全一致（仅 run_id 不同），与 v0.1 IP-R 语义一致。
