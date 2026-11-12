# Implementation Planning v0.2 Cold Validation — Reselection (STEP 06-U2)

**Stage:** `RESELECT_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_CASE`  
**Selection Round:** 2  
**Intervention Version:** 0.2.0  
**Reselected At:** 2026-09-21T08:58:00+08:00

## Purpose

Formal reselection of an Independent Cold Validation Case from the U1 Expanded Candidate Pool using the **unchanged** frozen Selection Policy (`case-selection-policy-v02.yaml`).

## Inputs

| Asset | Path |
|-------|------|
| Expanded Pool | `../pool-expansion/planning-v02-expanded-cold-candidate-pool.yaml` |
| Expanded Pool Freeze | `../pool-expansion/expanded-pool-freeze-manifest.yaml` |
| Selection Policy (frozen) | `../case-selection-policy-v02.yaml` |
| Contamination Review | `../pool-expansion/candidate-semantic-contamination-review.yaml` |
| Development Exposure Index | `../pool-expansion/planning-v02-development-exposure-index.yaml` |
| Previous Selection Result | `../case-selection-result-v02.yaml` |

## Outputs

| File | Description |
|------|-------------|
| `planning-v02-cold-reselection-eligibility.yaml` | Formal eligibility matrix |
| `planning-v02-cold-eligible-set.yaml` | Frozen eligible set before ranking |
| `planning-v02-cold-reselection-ranking.md` | Ranking scores and tie-break |
| `case-reselection-result-v02.yaml` | Selection decision |
| `reselection-audit-v02.md` | Audit trail |
| `reselection-freeze-manifest-v02.yaml` | Reselection freeze manifest |
| `IMPLEMENTATION-PLANNING-V02-COLD-RESELECTION-REPORT.md` | Full report (63 questions) |

## Selected Case Seal

`CASE-XBRL-009/implementation-planning/INTERVENTION-V02-CASE-SEAL.yaml`

## Decision

**SELECTED:** CASE-XBRL-009  
**Status:** UPSTREAM_PREPARATION_REQUIRED  
**NEXT:** PREPARE_SELECTED_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_UPSTREAM
