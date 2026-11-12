# Impact Intervention v0.1 — STEP 05-H

## Case Status (updated)

| Case | Status |
|------|--------|
| CASE-XBRL-001 | development_and_regression |
| CASE-XBRL-002 | **development_case** |
| CASE-XBRL-003 | reserved_for_cold_validation |

CASE-XBRL-002 is no longer `independent_validation_case` because `used_for_intervention_design = true`.

## Experiment Design

| Arm | Runs | Skill |
|-----|------|-------|
| Control | IA-G-001/002/003 | false |
| Treatment | IA-I-001/002/003 | xbrl-impact-analysis v0.1 |

## Files

- `impact-intervention-v0.1.yaml` — version manifest
- `intervention-traceability.yaml` — gap → rule → metric trace
- `freeze-manifest.yaml` — frozen hashes before treatment

## Next

STEP 05-I: Impact Intervention Lift Evaluator (compare Control vs Treatment — not scored here)
