# v0.3 Evaluation Strategy

**Strategy ID:** IP-V03-EVALUATION-STRATEGY-v1  
**Date:** 2026-09-21

---

## Objective

证明 v0.3 **Possibly Impacted Action Boundary Stabilization** 相较 v0.2 产生可验证 Capability Improvement，且不破坏 backward compatibility。

---

## Comparison Design

| Arm | Version | Mechanism | Purpose |
|-----|---------|-----------|---------|
| **Baseline (Control)** | v0.2.0 | RULE frozen | Current released capability |
| **Treatment** | v0.3.0 | RULE (build phase) | Primary hypothesis test |
| **Regression Anchor** | v0.2.0 vs v0.3.0 on CASE-001 | Backward compatibility | Must not regress |

**Only variable:** intervention_version (v0.2 → v0.3)

---

## Evaluation Phases (Order Fixed)

```
1. Treatment Lift    → CASE-XBRL-003 (development case)
2. Regression        → CASE-XBRL-001 (baseline case)
3. Generalization    → CASE-XBRL-002 (secondary track)
4. Independent Cold  → NEW sealed case (not CASE-009 for rule design)
5. Release           → if all blocking gates pass
```

---

## Principles Preserved from v0.2

| Principle | v0.3 Application |
|-----------|------------------|
| Independent Evaluation | Evaluator-side golden frozen; planner never sees golden |
| Cold Validation | New independent cold case post-treatment |
| Regression Protection | CASE-001 mandatory before cold |
| No Golden Leakage | Cold case not used in spec/build |
| Metric Integrity | SBR tracked explicitly to catch stable-wrong masking |

---

## Primary Success Proof

**Hypothesis H-V03-PRIMARY-01 validated if:**

1. CASE-003 treatment: SBR=0, P04=0, P12(DTO)=0 across 3 runs
2. UCR ≥ v0.2 treatment best run
3. CASE-001: REGRESSION_PASS
4. New cold case: COLD_VALIDATED_PASS (3 runs, score ≥95)

---

## Secondary Track Proof (Non-blocking for Primary Release Scope)

- CASE-002 SCR ≥90% (RD-V03-003)
- CASE-003 SCR ≥90% + CI eliminated (RD-V03-002)

---

## What This Strategy Does NOT Do

- 不修改 v0.2 eval artifacts
- 不跳过 regression 直接 cold
- 不用 cold golden 训练 v0.3 rule
- 不宣称 cross-domain L5
