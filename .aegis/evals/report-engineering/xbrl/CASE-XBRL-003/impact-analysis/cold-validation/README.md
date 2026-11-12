# CASE-XBRL-003 Impact Analysis Cold Validation — Prep & Freeze

> STEP 05-L2 | Independent Cold Validation Experiment Preparation

## Status

- **Experiment:** IA-COLD-CASE-XBRL-003-v1
- **Prep:** FROZEN
- **Runs:** IA-CV-001/002/003 **NOT EXECUTED**

## Purpose

在 **未参与 Intervention 设计** 的独立 Case 上，验证 `xbrl-impact-analysis v0.1.0` 泛化能力。

## Frozen Assets

| Asset | Path |
|-------|------|
| Temporal Cutoff | `temporal-cutoff.yaml` |
| Golden | `evaluator-assets/golden-impact-checklist.yaml` |
| Eval Spec | `evaluator-assets/eval-spec.yaml` |
| Gate | `cold-validation-gate.yaml` |
| Leakage Policy | `cold-validation-leakage-policy.yaml` |
| Runner Prompt | `cold-validation-runner-prompt.md` |
| Experiment | `cold-validation-experiment.yaml` |
| Freeze Manifest | `freeze-manifest.yaml` |

## Context Isolation

```
STEP 05-L2 Prep/Golden Context → STOP
════════ HARD ISOLATION ════════
Fresh Runner → IA-CV-001/002/003 (mutually invisible)
════════ HARD ISOLATION ════════
Fresh Evaluator → STEP 05-N
```

## Next

`RUN_CASE_XBRL_003_IMPACT_COLD_VALIDATION`
