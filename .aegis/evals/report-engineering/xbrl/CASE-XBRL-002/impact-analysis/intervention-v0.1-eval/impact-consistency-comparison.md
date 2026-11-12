# Impact Consistency Comparison — Control vs Treatment

## Cross-Run Stability

| Arm | SCR | Score Range | Variance |
|-----|-----|-------------|----------|
| Control (IA-G) | 1.000 | 88–88 | 0 |
| Treatment (IA-I) | 1.000 | 94–94 | 0 |

Both arms **fully deterministic** — no stochastic instability.

## Stable-but-Wrong

| Arm | WCR | Items |
|-----|-----|-------|
| Control | 11.1% (2/18) | INSTANCE-TBL, EXPORT-MOUNT |
| Treatment | **0%** | — |

Treatment converted both Stable-but-Wrong → Stable-and-Correct.

## Item Count

| Arm | impact_items | impacted | possibly | verification | unknown |
|-----|--------------|----------|----------|--------------|---------|
| Control | 19 | 3 | 6 | 5 | 4 |
| Treatment | 22 | 4 | 8 | 5 | 4 |

Treatment adds 3 items (Atom, InstanceSel, ExportMount) without removing correct items.
