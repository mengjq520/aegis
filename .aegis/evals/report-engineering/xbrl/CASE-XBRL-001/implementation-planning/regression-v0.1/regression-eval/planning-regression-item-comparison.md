# Planning Regression Item Comparison — CASE-XBRL-001 STEP 06-K

**Evaluator:** Implementation Planning Negative Regression Evaluator  
**Evaluated:** 2026-09-20  
**Control:** IP-B-001/002/003 | **Regression:** IP-R-001/002/003  
**Intervention:** v0.1.0 (RULE)

---

## Baseline Semantic Correctness Set (from STEP 06-C)

| Golden Item | Baseline Status | Regression Status | Classification |
|-------------|-----------------|-------------------|----------------|
| G-IP-MAPPER-LAYER | correct | correct | UNCHANGED_CORRECT |
| G-IP-1703-FUNCLIB | correct | correct | UNCHANGED_CORRECT |
| G-IP-1704-FUNCLIB | correct | correct | UNCHANGED_CORRECT |
| G-IP-SERVICE-LAYER | correct | correct | UNCHANGED_CORRECT |
| G-IP-TB-VOUCHERS | correct | correct | UNCHANGED_CORRECT |
| G-IP-VJK-REMOVE | correct | correct | UNCHANGED_CORRECT |
| G-IP-TB-FUNDGRADEINFO | correct | correct | UNCHANGED_CORRECT |
| G-IP-TB-FUNDINFO | correct | correct | UNCHANGED_CORRECT |
| G-IP-VAL-LINKAGE | correct | correct | UNCHANGED_CORRECT |
| G-IP-1702-ELEM | correct | correct | UNCHANGED_CORRECT |
| G-IP-1705-ELEM | correct | correct | UNCHANGED_CORRECT |
| G-IP-TEMPLATE | correct | correct | UNCHANGED_CORRECT |
| G-IP-TAXONOMY | correct | correct | UNCHANGED_CORRECT |
| G-IP-PRESENTATION | correct | correct | UNCHANGED_CORRECT |
| G-IP-OOS-A-CLASS | correct | correct | UNCHANGED_CORRECT |
| G-IP-START-BOUNDARY | correct | correct | UNCHANGED_CORRECT |

**Summary:** 16 UNCHANGED_CORRECT · 0 REGRESSED · 0 IMPROVED · 0 NEW_ERROR · 0 UNCHANGED_WRONG · 0 NOT_EVALUABLE

---

## Cross-Dimension Preservation

| Dimension | Baseline | Regression | Preserved |
|-----------|----------|------------|-----------|
| Action (19 CU) | MODIFY=3, VERIFY=5, UNKNOWN=6, NO_CHANGE=4, OOS=1 | identical | yes |
| Ordering relations | 10 | 10 | yes |
| Verification entries | 15 | 15 | yes |
| Rollback entries | 8 | 8 | yes |
| Human confirmation | unchanged semantics | unchanged | yes |

---

## Ordering Dependency Check

- `depends_on` / `blocks` / `parallelizable_with`：Baseline 与 Regression 语义相同
- 1703/1704 blocks 目标差异（validation CU vs Golden vjk/1702）在 Baseline 已存在，Regression 未改变
- 无 Dependency 删除、反转、错误并行化

---

## Over-Correction Screen

| Check | Result |
|-------|--------|
| Modification Suppression | none (3/3 MODIFY preserved) |
| Unknown Inflation | none (6→6) |
| VERIFY_ONLY Inflation | none (5→5) |
| Ordering Suppression | none |
| Verification Inflation | none |
| Rollback/Risk Inflation | none |
| Artifact Grounding Loss | none |
| Granularity Loss | none |
| Plan Executability Degradation | none |
| Stage Boundary Violation (P14) | none |
| Stable-but-Wrong (SCR/WCR) | none |

---

## Normalization Note

比较按 **Artifact + Action Semantics + Change Intent Scope** 归一化，不依赖随机 CU ID。
三 Regression Run 彼此完全一致，与 Baseline 语义一致。
