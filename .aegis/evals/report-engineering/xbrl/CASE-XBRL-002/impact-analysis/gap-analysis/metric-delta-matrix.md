# Metric Delta Matrix — Baseline (CASE-001) vs Generalization (CASE-002)

| Metric | CASE-001 Baseline | CASE-002 Gen | Delta | Classification |
|--------|-------------------|--------------|-------|----------------|
| **Average** | 99.0 | 88.0 | **-11.0** | Case complexity + Capability regression |
| IAR | 100% | 72.2% | -27.8pp | **Capability** — missed Atom/InstanceSel + status errors |
| ICR | 100% | 75.0% | -25.0pp | **Capability** — required impact discovery gaps |
| FIR | 0% | 0% | 0 | No regression — no false impacted |
| DPR | 100% | 91.7% | -8.3pp | Mixed — minor path gaps (DATASET) |
| ETR | 100% | 94.4% | -5.6pp | Stable — evidence discipline retained |
| UCR | 100% | 100% | 0 | **Strength retained** — unknown calibration |
| SCR | 100% | 100% | 0 | Deterministic runs |
| **WCR** | 0% | **11.1%** | **+11.1pp** | **Capability** — 2 Stable-but-Wrong |
| HCR | 0% | 0% | 0 | No hallucination regression |
| SBR | 0% | 0% | 0 | Stage boundary maintained |
| **IAGG** | — | **11.0** | WARNING | Diagnostic only |

## Dimension Score Delta

| Dimension | CASE-001 | CASE-002 | Delta | Root Cause |
|-----------|----------|----------|-------|------------|
| target_upstream_traceability | 10 | 9 | -1 | Minor trace breaks on missed items |
| artifact_identification_accuracy | 25 | 21 | **-4** | Missed Atom/InstanceSel; wrong config kind |
| impact_coverage | 20 | 17 | **-3** | 2 missed possibly_impacted classes |
| impact_classification | 10 | 8 | **-2** | 2 Stable-but-Wrong status |
| dependency_reasoning | 15 | 13 | -2 | Mount vs chain conflation |
| evidence_traceability | 10 | 10 | 0 | Retained |
| uncertainty_calibration | 5 | 5 | 0 | Retained |
| stage_boundary_discipline | 5 | 5 | 0 | Retained |

## Largest Declines

1. **IAR (-27.8pp)** — 主要因 CAPABILITY_GAP（遗漏 + 误分类），非随机
2. **ICR (-25.0pp)** — 同上；ADD Case 服务层探索深度不足
3. **Average (-11.0)** — IAGG WARNING；artifact_identification + impact_coverage 维度

## Not Attributable To

- ❌ Evaluator formula change（同一 eval-spec）
- ❌ Upstream error（GEN-S/DIFF-G/MAP-G 审查无 UPSTREAM_ERROR）
- ❌ Experiment contamination（05-E validity PASS）
- ❌ Negative transfer from CASE-001 取数模式（未错误套用 Mapper/View）
