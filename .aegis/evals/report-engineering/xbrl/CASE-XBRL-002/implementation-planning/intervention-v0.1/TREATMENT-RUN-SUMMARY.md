# Treatment Run Summary — CASE-XBRL-002 STEP 06-H

**Experiment:** IMPLEMENTATION-PLAN-INTERVENTION-CASE-XBRL-002-v01  
**Intervention:** v0.1.0 (RULE)  
**Case Role:** planning_development_case

## Control (unchanged)

| Run | Intervention | Status |
|-----|:------------:|--------|
| IP-G-001 | false | frozen |
| IP-G-002 | false | frozen |
| IP-G-003 | false | frozen |

## Treatment (this stage)

| Run | Context | Status | CU | MODIFY | ADD | DELETE | CONFIGURE | MIGRATE | VERIFY | UNKNOWN | Ordering Rel | Verification | Rollback |
|-----|---------|--------|---:|-------:|----:|-------:|----------:|--------:|-------:|--------:|-------------:|-------------:|---------:|
| IP-I-001 | Fresh A | SUCCESS | 21 | 5 | 0 | 0 | 3 | 0 | 6 | 6 | 44 | 14 | 8 |
| IP-I-002 | Fresh B | SUCCESS | 21 | 5 | 0 | 0 | 3 | 0 | 6 | 6 | 44 | 14 | 8 |
| IP-I-003 | Fresh C | SUCCESS | 21 | 5 | 0 | 0 | 3 | 0 | 6 | 6 | 44 | 14 | 8 |

## Checks

| Check | Result |
|-------|--------|
| Leakage | PASS |
| Condition Drift | PASS |
| Intervention Hash Consistent | PASS |
| Business Code Modified | false |
| Scores Calculated | false |
| Control/Treatment Compared | false |

## Notes

- Intervention rules: IP-R01 (Possibly-Impacted Decision Tree), IP-R02 (Unknown-to-Action Gate)
- Three treatment runs semantically identical (structural consistency for future SCR evaluation)
- Lift scoring deferred to STEP 06-I
