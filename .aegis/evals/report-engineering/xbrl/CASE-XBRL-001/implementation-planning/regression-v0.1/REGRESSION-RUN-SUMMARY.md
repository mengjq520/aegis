# Regression Run Summary — CASE-XBRL-001 STEP 06-J

**Experiment:** IMPLEMENTATION-PLAN-REGRESSION-CASE-XBRL-001-v01  
**Intervention:** v0.1.0 (RULE) — Lift Accepted, Pending Regression  
**Case Role:** planning_baseline_and_regression_case

## Experiment Conditions

| Field | Value |
|-------|-------|
| Control Runs | IP-B-001, IP-B-002, IP-B-003 (frozen) |
| Regression Runs | IP-R-001, IP-R-002, IP-R-003 |
| Only Variable | intervention_v0.1 |
| Intervention Hash | `e9b57522a6ba6da4f5d05c4f38f844e906fb3d7d9412f4ec9bffd1167985ebe3` |
| Baseline/Regression Comparable | **true** |

## Run Status

| Run | Context | Status | CU | MODIFY | VERIFY | UNKNOWN | NO_CHANGE | OOS | Ordering Rel | Verification | Rollback |
|-----|---------|--------|---:|-------:|-------:|--------:|----------:|----:|-------------:|-------------:|---------:|
| IP-R-001 | Fresh A | SUCCESS | 19 | 3 | 5 | 6 | 4 | 1 | 10 | 15 | 8 |
| IP-R-002 | Fresh B | SUCCESS | 19 | 3 | 5 | 6 | 4 | 1 | 10 | 15 | 8 |
| IP-R-003 | Fresh C | SUCCESS | 19 | 3 | 5 | 6 | 4 | 1 | 10 | 15 | 8 |

ADD/DELETE/CONFIGURE/MIGRATE: 0 across all runs.

## Checks

| Check | Result |
|-------|--------|
| Leakage | PASS |
| Condition Drift | PASS |
| Intervention Hash Consistent | PASS |
| Cross-run Visibility | false |
| Baseline Runs Read | false |
| CASE-002 Answers Read | false |
| Scores Calculated | true (STEP 06-K) |
| Baseline/Regression Compared | true (STEP 06-K) |

## Notes

- Structural counts from STEP 06-J; correctness evaluation in STEP 06-K.
- **STEP 06-K Decision:** REGRESSION_PASS — see `../regression-eval/`.
- **Next:** SELECT_IMPLEMENTATION_PLANNING_COLD_VALIDATION_CASE
