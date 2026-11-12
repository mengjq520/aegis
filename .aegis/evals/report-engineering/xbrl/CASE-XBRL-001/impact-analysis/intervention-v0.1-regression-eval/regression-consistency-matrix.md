# Regression Consistency Matrix

## Cross-Run Stability

| Arm | SCR | Score Range | WCR |
|-----|-----|-------------|-----|
| Baseline (IA-B) | 1.000 | 99–99 | 0% |
| Regression (IA-R) | 1.000 | 99–99 | 0% |

## Item-Level Cross-Run Consistency (IA-R)

| Item | IA-R-001 | IA-R-002 | IA-R-003 | Consistent |
|------|----------|----------|----------|------------|
| All 19 impact_items | ✓ | ✓ | ✓ | **Yes** |

## Baseline vs Regression Structural Parity

| Metric | IA-B (avg) | IA-R (avg) | Delta |
|--------|------------|------------|-------|
| impact_item_count | 19 | 19 | 0 |
| impacted | 4 | 4 | 0 |
| possibly_impacted | 5 | 5 | 0 |
| verification_only | 2 | 2 | 0 |
| not_impacted | 4 | 4 | 0 |
| unknown | 3 | 3 | 0 |
| out_of_scope | 1 | 1 | 0 |

**Conclusion:** Intervention v0.1 未引入跨 Run 不稳定，亦未改变 Baseline 结构性输出。
