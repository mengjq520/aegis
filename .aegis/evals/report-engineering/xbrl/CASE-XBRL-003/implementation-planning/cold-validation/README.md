# CASE-XBRL-003 Planning Independent Cold Validation — Prep & Freeze

> STEP 06-L2 | Experiment Preparation (Runs NOT EXECUTED)

## Status

- **Experiment:** IMPLEMENTATION-PLANNING-COLD-CASE-XBRL-003-v1
- **Prep:** FROZEN
- **Runs:** IP-CV-001/002/003 **EXECUTED** (STEP 06-M)

## Purpose

在 **未参与 Planning Intervention 设计** 的独立 Case 上，验证 `xbrl-implementation-planning Intervention v0.1.0 (RULE)` 泛化能力。

## Evidence Chain

| Case | Role |
|------|------|
| CASE-XBRL-001 | baseline + regression |
| CASE-XBRL-002 | development + intervention lift |
| CASE-XBRL-003 | independent cold validation |

## Frozen Assets

| Asset | Path |
|-------|------|
| Temporal Cutoff | `planning-temporal-cutoff.yaml` |
| Golden | `evaluator-assets/golden-implementation-plan.yaml` |
| Eval Spec | `evaluator-assets/eval-spec.yaml` |
| Assertions | `evaluator-assets/assertions.yaml` |
| Gate | `cold-validation-gate.yaml` |
| Leakage Policy | `cold-validation-leakage-policy.yaml` |
| Runner Prompt | `cold-validation-runner-prompt.md` |
| Experiment | `cold-validation-experiment.yaml` |
| Freeze Manifest | `freeze-manifest.yaml` |

## Context Isolation

```
STEP 06-L2 Golden/Prep Context → STOP
════════ HARD ISOLATION ════════
Fresh Runner → IP-CV-001/002/003 (mutually invisible)
════════ HARD ISOLATION ════════
Fresh Evaluator → Cold Validation Evaluator
```

## Run Outputs

`.aegis/runs/CASE-XBRL-003/implementation-planning-cold-validation/IP-CV-{001,002,003}/`

## Run Control (STEP 06-M)

`run-control/planning-cold-run-leakage-check.yaml`  
`run-control/planning-cold-run-condition-check.yaml`  
`run-control/planning-cold-run-completeness.yaml`  
`run-control/COLD-RUN-SUMMARY.md`

## Cold Validation Eval (STEP 06-N)

Decision: **COLD_VALIDATION_PARTIAL** (avg 83.33)  
Path: `../cold-validation-eval/`

## Next

`IMPLEMENTATION_PLANNING_COLD_VALIDATION_GAP_ANALYSIS`
