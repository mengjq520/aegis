# IMPLEMENTATION-PLANNING-REGRESSION-REPORT

**Evaluator:** Aegis XBRL Report Engineering — STEP 06-K  
**Case:** CASE-XBRL-001 (`planning_baseline_and_regression_case`)  
**Intervention:** xbrl-implementation-planning v0.1.0 (RULE)  
**Evaluated:** 2026-09-20

---

## Executive Summary

Intervention v0.1 **未破坏** CASE-XBRL-001 原有 Implementation Planning 能力。Baseline 与 Regression 输出语义完全一致，16/16 Planner-visible Golden Item **UNCHANGED_CORRECT**。**Decision: REGRESSION_PASS** — 允许准备 CASE-XBRL-003 Planning Cold Validation。

---

## Experiment Validity

| Check | Result |
|-------|--------|
| IP-R-001/002/003 SUCCESS | yes |
| Leakage | PASS |
| Condition Drift | PASS |
| Only Variable = intervention v0.1 | yes |
| Frozen Runs Modified | no |
| Regression Gate Frozen | no (diagnostic only) |

---

## Score Summary

| Metric | Baseline | Regression | Delta |
|--------|----------|------------|-------|
| **Average** | 99.0 | 99.0 | **0.0** |
| IPAR | 100% | 100% | 0 |
| IPCR | 100% | 100% | 0 |
| FAR | 0% | 0% | 0 |
| OAR | 100% | 100% | 0 |
| VCR | 100% | 100% | 0 |
| RCR | 100% | 100% | 0 |
| ETR | 100% | 100% | 0 |
| UCR | 100% | 100% | 0 |
| SCR | 100% | 100% | 0 |
| WCR | 0% | 0% | 0 |
| HCR | 0% | 0% | 0 |
| SBR | 0% | 0% | 0 |

---

## Correctness Preservation

| Metric | Value |
|--------|-------|
| BCPR (diagnostic) | **100%** (16/16) |
| REGRESSED | 0 |
| NEW_ERROR | 0 |
| IMPROVED | 0 |
| Modification Suppression | 0 (3/3 MODIFY preserved) |
| Unknown Inflation | 0 (6→6) |
| VERIFY_ONLY Inflation | 0 (5→5) |
| Ordering Suppression | 0 |
| Stable-but-Wrong | none |

---

## Rule Regression Review

| Rule | CASE-002 Lift | CASE-001 Regression | Recommendation |
|------|---------------|---------------------|----------------|
| IP-R01 Possibly-Impacted Tree | SCR 66.7%→100% | no effect | KEEP |
| IP-R02 Unknown-to-Action Gate | P12 eliminated | no effect | KEEP |

---

## Intervention Status After Regression

```yaml
lift_accepted: true
regression_passed: true
pending_independent_cold_validation: true
rule_candidate: lift_accepted_and_regression_passed
released: false
planning_skill_required_final: false
```

---

## Routing

| Item | Value |
|------|-------|
| **Decision** | **REGRESSION_PASS** |
| **Next** | `PREPARE_CASE_XBRL_003_IMPLEMENTATION_PLANNING_COLD_VALIDATION` |
| STEP 06 Close | **not yet** (CASE-003 Planning Cold Validation required) |
| CASE-001/002 as Cold Case | **forbidden** |

---

## Artifacts

- `eval-manifest.yaml`
- `baseline-scorecard-ref.yaml` / `regression-scorecard.yaml`
- `planning-regression-metric-delta.yaml`
- `baseline-correct-preservation.yaml`
- `planning-regression-item-comparison.md`
- `planning-negative-regression-matrix.yaml`
- `planning-intervention-rule-regression-review.yaml`
- `planning-regression-failure-analysis.yaml`
- `regression-attribution.yaml`
- `regression-decision.yaml`
