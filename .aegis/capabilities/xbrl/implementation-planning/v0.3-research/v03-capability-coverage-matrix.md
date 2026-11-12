# v0.3 Capability Coverage Matrix

**Matrix ID:** IP-V03-COVERAGE-MATRIX-v1  
**Date:** 2026-09-21

---

| Scenario | Task Family | v0.2 Support | Evidence | Gap ID | Priority |
|----------|-------------|--------------|----------|--------|----------|
| 单模块 logic fix / ReplaceUtil 修复 | TF-01 | **Strong** | CASE-009 cold 99; CASE-001 reg 99 | — | — |
| 生产问题取数逻辑 MODIFY（科目方案） | TF-01 | **Strong** | CASE-001 baseline 99 | — | — |
| 新报告类型 + 模板 + 元素 ADD | TF-02 | **Partial** | CASE-002 SCR 66.7% | D04 | 4 |
| 份额净值精度公告 config-before-code | TF-02 | **Partial** | CASE-002 generalization | D04 | 4 |
| 分级继承多模块 workflow | TF-03 | **Partial** | CASE-003 LIFT_PARTIAL | D01,D02,D06,D07 | 1–3,5 |
| possibly_impacted DTO 边界 | TF-03 | **Weak** | stable-wrong + over-certainty | D01, D02 | 1–2 |
| 跨层 data_dependency 传播 | TF-03 | **Weak** | gap clusters + partial v0.2 fix | D06 | 3 |
| not_impacted VERIFY inflation | TF-03 | **Partial** | 1/3 run residual | D03 | 6 |
| requirement 验证独立分解 | TF-03 | **Partial** | v0.2 closed single case | D08 | 9 |
| 多 task family cold 覆盖 | All | **Weak** | 1 cold case only | D05 | 7 |
| 上游粒度不一致 | TF-01/03 | **Unknown** | CASE-001 informational | D10 | 10 |
| 领域模式复用 | All | **None** | RULE-only structural | D11 | 11 |
| SCR/UCR/SBR 判定 calibration | All | **Weak** | metric tension | D09 | 8 |

---

## Coverage Summary

| Support Level | Scenario Count |
|---------------|----------------|
| Strong | 2 |
| Partial | 5 |
| Weak | 4 |
| None/Unknown | 2 |

**Primary uncovered zone:** TF-03 inherit + possibly_impacted boundary (G05, G02, G07)
