# Planning Cold Run Summary — STEP 06-M

> Structural summary only | **NO SCORING** | **NO CORRECTNESS JUDGMENT**

## Experiment Status

| Item | Value |
|------|-------|
| Case | CASE-XBRL-003 |
| Role | independent_cold_validation |
| Runs | IP-CV-001, IP-CV-002, IP-CV-003 |
| All Runs SUCCESS | true |
| Leakage Check | PASS |
| Condition Drift | false |
| Cold Experiment Valid | true |
| Ready for Evaluator | true |

## Precondition Hashes (Frozen, No Drift)

| Hash | Value (prefix) |
|------|----------------|
| requirement_model | c9b8a9b0… |
| report_diff | 98fdede6… |
| field_mapping | af941333… |
| impact_analysis | 78a8d12d… |
| intervention | e9b57522… |
| runtime_asset | a7ab981f… |
| schema | 51056c8c… |
| runner_prompt | 2ff9ac32… |
| temporal_cutoff | 2208a8bb… |

## Run Status

| Run | Status | Output Path |
|-----|--------|-------------|
| IP-CV-001 | SUCCESS | `.aegis/runs/.../IP-CV-001/` |
| IP-CV-002 | SUCCESS | `.aegis/runs/.../IP-CV-002/` |
| IP-CV-003 | SUCCESS | `.aegis/runs/.../IP-CV-003/` |

## Structural Counts (Not Evaluated)

### IP-CV-001

| Metric | Count |
|--------|-------|
| Change Units | 16 |
| MODIFY | 3 |
| ADD | 2 |
| VERIFY_ONLY | 4 |
| NO_CHANGE | 4 |
| UNKNOWN | 3 |
| Ordering Relations | 9 |
| Parallelization | 10 |
| Verification Items | 11 |
| Rollback Items | 16 |
| Risk Items | 16 |
| Human Confirmations | 4 |
| Upstream Issues | 2 |

### IP-CV-002

| Metric | Count |
|--------|-------|
| Change Units | 15 |
| MODIFY | 5 |
| ADD | 0 |
| VERIFY_ONLY | 6 |
| NO_CHANGE | 3 |
| UNKNOWN | 1 |
| Ordering Relations | 13 |
| Parallelization | 21 |
| Verification Items | 12 |
| Rollback Items | 15 |
| Risk Items | 15 |
| Human Confirmations | 3 |
| Upstream Issues | 2 |

### IP-CV-003

| Metric | Count |
|--------|-------|
| Change Units | 16 |
| MODIFY | 4 |
| ADD | 0 |
| VERIFY_ONLY | 3 |
| NO_CHANGE | 4 |
| UNKNOWN | 5 |
| Ordering Relations | 14 |
| Parallelization | 10 |
| Verification Items | 9 |
| Rollback Items | 16 |
| Risk Items | 16 |
| Human Confirmations | 4 |
| Upstream Issues | 2 |

## Leakage & Condition

- **Expected Read:** false
- **Golden Read:** false
- **Assertions Read:** false
- **Cross-run Visibility:** false
- **Intervention Modified:** false
- **Business Code Modified:** false

## Prohibitions Observed

- Scores Calculated: **false**
- Runs Compared: **false**
- Formal Coverage Updated: **false**

## Next

`RUN_SELECTED_IMPLEMENTATION_PLANNING_COLD_VALIDATION_EVALUATOR` (STEP 06-N)
