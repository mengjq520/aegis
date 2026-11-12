# Implementation Planning v0.2 Regression Report — CASE-XBRL-001 STEP 06-T

**Evaluated:** 2026-09-20  
**Decision:** REGRESSION_PASS  
**Control:** v0.1.0 (IP-R-001/002/003) | **Treatment:** v0.2.0 (REG-V02-001/002/003)

---

## 1. Experiment Validity

| Question | Answer |
|----------|--------|
| Experiment Valid? | **Yes** |
| v0.1 / v0.2 Comparable? | **Yes** |
| Lift Precondition | **LIFT_PARTIAL** (experiment_valid=true; 不阻止 Regression) |
| CASE-XBRL-001 Role | **baseline_and_regression_case** |
| v0.1 Control Runs | **IP-R-001, IP-R-002, IP-R-003** |
| Why IP-R not IP-B? | IP-R = v0.1 已验证行为；IP-B = pre-intervention baseline |
| v0.2 Regression Runs | **REG-V02-001, REG-V02-002, REG-V02-003** |
| Runtime Hash Consistent? | **Yes** (`daedb124...`) |
| Leakage? | **None** |
| Condition Drift? | **None** |

---

## 2. Metric Comparison

| Metric | v0.1 | v0.2 | Delta |
|--------|-----:|-----:|------:|
| Average | 99.0 | 99.0 | 0.0 |
| IPAR | 1.000 | 1.000 | 0.000 |
| IPCR | 1.000 | 1.000 | 0.000 |
| FAR | 0.000 | 0.000 | 0.000 |
| OAR | 1.000 | 1.000 | 0.000 |
| VCR | 1.000 | 1.000 | 0.000 |
| RCR | 1.000 | 1.000 | 0.000 |
| ETR | 1.000 | 1.000 | 0.000 |
| UCR | 1.000 | 1.000 | 0.000 |
| SCR | 1.000 | 1.000 | 0.000 |
| WCR | 0.000 | 0.000 | 0.000 |
| HCR | 0.000 | 0.000 | 0.000 |
| SBR | 0.000 | 0.000 | 0.000 |

---

## 3. Semantic Preservation

| Count | Value |
|-------|------:|
| v0.1 Correct Semantic Items | 16 |
| Preserved Correct | 16 |
| REGRESSED | 0 |
| IMPROVED | 0 |
| NEW_ERROR | 0 |

---

## 4. Over-Correction Screen

| Check | Detected |
|-------|----------|
| Modification Suppression | **No** — 3/3 MODIFY preserved |
| MODIFY → UNKNOWN | **No** |
| MODIFY → VERIFY_ONLY | **No** |
| Unknown Inflation | **No** — 6→6 |
| VERIFY_ONLY Inflation | **No** — 5→5 |
| Ordering Suppression | **No** |
| Dependency Loss | **No** |
| Unsupported Ordering (P08) | **No** |
| Artifact Granularity Regression | **No** |
| Verification Inflation | **No** |
| Verification Omission | **No** |
| Risk/Rollback Inflation | **No** |
| Plan Executability Regression (P18) | **No** |
| Evidence Traceability Regression | **No** |

---

## 5. Failure Taxonomy (P01–P18)

All **zero** across three runs. No new P01/P03/P07/P08/P09/P12/P13/P14/P17/P18.

---

## 6. Regression Severity

| Severity | Count |
|----------|------:|
| Critical | 0 |
| High | 0 |
| Medium | 0 |
| Low | 0 |

No new Stable-but-Wrong. **WCR = 0%**.

---

## 7. VCPR

**VCPR = 1.000 (16/16)** — diagnostic_only: true

---

## 8. Rule Delta Regression Summary

| Rule | Operation | CASE-001 Effect | Recommendation |
|------|-----------|-----------------|----------------|
| IP-R01 | REFINE | none | KEEP |
| IP-R02 | REFINE | none | KEEP |
| IP-R03 | ADD | none (companion VERIFY 与 v0.1 等效) | KEEP |
| IP-R04 | ADD | none (VAL-LINKAGE 已存在) | KEEP |
| IP-R05 | ADD | none (NO_CHANGE 保留) | KEEP |

No rules require REVERT. No SPEC_RUNTIME_DRIFT.

---

## 9. Lift + Backward Compatibility

| Question | Answer |
|----------|--------|
| v0.2 Lift Still Supported? | **Yes** (LIFT_PARTIAL on CASE-003) |
| v0.2 Backward Compatible? | **Yes** (REGRESSION_PASS on CASE-001) |
| v0.2 Current Status | **treatment_lift_accepted_regression_passed** |
| Independent Cold Validation Allowed? | **true** |
| Original v0.1 Cold Case Reusable? | **false** |
| New Planning-specific Clean Case Required? | **true** |
| STEP 06 Close Allowed? | **false** |
| STEP 07 Allowed? | **false** |

---

## 10. Final Decision

**REGRESSION_PASS**

**NEXT:** SELECT_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_CASE
