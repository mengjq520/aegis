# Impact Cold Validation Report — CASE-XBRL-003

> STEP 05-N | xbrl-impact-analysis v0.1.0 Independent Cold Validation Evaluator

## Decision

**COLD_VALIDATION_PASS**

## Scores

| Run | Score |
|-----|-------|
| IA-CV-001 | **94.75** |
| IA-CV-002 | **94.75** |
| IA-CV-003 | **94.75** |
| **Average** | **94.75** |

## Metrics (Aggregate)

| Metric | Value | Gate |
|--------|-------|------|
| IAR | 93.75% | ≥90% ✓ |
| ICR | 93.75% | ≥90% ✓ |
| FIR | 0% | ≤5% ✓ |
| DPR | 93.75% | ≥90% ✓ |
| ETR | 96.88% | ≥90% ✓ |
| UCR | 100% | ≥90% ✓ |
| SCR | 100% | ≥90% ✓ |
| WCR | 0% | =0 ✓ |
| HCR | 0% | =0 ✓ |
| SBR | 0% | =0 ✓ |

## Experiment Validity

- **Valid:** yes
- **CASE Seal:** valid, independent_cold_validation
- **Leakage:** none
- **Drift:** none
- **Cross-run visibility:** false

## Key Findings

### Strengths

- 4 critical impacted artifacts 全部正确识别
- Service/Atom 分层（INT-001）正确
- Table-level impacted（INT-003）正确
- not_impacted 均有排除证据（CN-03、diff UNCHANGED）
- unknown 校准正确（DTO 字段名、专用 method 未编造）
- 三 Run 100% 一致，WCR=0
- 无 Invented Artifact / Invented Symbol / Critical Failure

### Sole Systematic Gap

- **G-IA-B3-MAPPER-LAYER** verification_only 遗漏（I08 × 3 runs）
- Root cause: **CAPABILITY_GAP** — Verification Sweep 对 Mapper/Criteria 层覆盖不足
- 非 Critical；不影响 PASS

## Coverage Added by CASE-003

- interface artifact（InstanceInheritService）
- instance inherit optional checkbox 工作流
- tuplePid=6843 分级/总层面 inherit 粒度
- gradeSegment 配对 control_dependency

## Still Unvalidated

- package, procedure, job, test, deployment, runtime_config
- test_dependency, runtime_dependency, out_of_scope

## Capability Status

| Field | Value |
|-------|-------|
| capability | xbrl-impact-analysis v0.1.0 |
| status | **pilot_validated_candidate** |
| implementation | model_plus_contract_plus_intervention |
| skill_required | **true** |
| maturity | **L4_EARLY_GENERALIZATION** |

## STEP 05 / 06

| Gate | Allowed |
|------|---------|
| STEP 05 Close | **true** |
| STEP 06 Start | **true** |

**NEXT:** START_STEP_06_IMPLEMENTATION_PLANNING_CONTRACT
