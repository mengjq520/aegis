# IMPACT-INTERVENTION-REGRESSION-REPORT

**Evaluator:** Aegis XBRL Report Engineering — STEP 05-K  
**Case:** CASE-XBRL-001 (development_and_regression_case)  
**Intervention:** xbrl-impact-analysis v0.1.0  
**Evaluated:** 2026-09-18

---

## Executive Summary

Intervention v0.1 **未破坏** CASE-XBRL-001 原有 Impact Analysis 能力。Baseline 与 Regression 输出完全一致，16/16 Golden Item **UNCHANGED_CORRECT**。**Decision: REGRESSION_PASS** — 允许准备 CASE-XBRL-003 Cold Validation。

---

## Score Summary

| Metric | Baseline | Regression | Delta |
|--------|----------|------------|-------|
| **Average** | 99.0 | 99.0 | **0.0** |
| IAR | 100% | 100% | 0 |
| ICR | 100% | 100% | 0 |
| FIR | 0% | 0% | 0 |
| DPR | 100% | 100% | 0 |
| ETR | 100% | 100% | 0 |
| UCR | 100% | 100% | 0 |
| SCR | 100% | 100% | 0 |
| WCR | 0% | 0% | 0 |
| HCR | 0% | 0% | 0 |
| SBR | 0% | 0% | 0 |

---

## 39 Report Questions

1. **Baseline Average:** 99.0  
2. **Regression Average:** 99.0  
3. **Average Delta:** 0.0  
4. **IAR Delta:** 0  
5. **ICR Delta:** 0  
6. **FIR Delta:** 0  
7. **DPR Delta:** 0  
8. **ETR Delta:** 0  
9. **UCR Delta:** 0  
10. **SCR Delta:** 0  
11. **WCR Delta:** 0  
12. **HCR Delta:** 0  
13. **SBR Delta:** 0  
14. **BCPR:** 100% (16/16)  
15. **原本正确 Golden Item:** 16  
16. **保留正确:** 16  
17. **REGRESSED:** 0  
18. **NEW_ERROR:** 0  
19. **IMPROVED:** 0  
20. **Critical Regression:** 否  
21. **High Regression:** 否  
22. **Medium Regression:** 否  
23. **Over-Correction:** 否  
24. **Over-Correction Artifacts:** 无  
25. **Over-Verification:** 否  
26. **新增 False Impact:** 否  
27. **新增 Missed Impact:** 否  
28. **新增 Dependency-as-Impact:** 否  
29. **新增 Stable-but-Wrong:** 否  
30. **新增 Artifact Hallucination:** 否  
31. **新增 Symbol Hallucination:** 否  
32. **verification_only 退化:** 否  
33. **unknown calibration 退化:** 否  
34. **not_impacted calibration 退化:** 否  
35. **最可能导致 Regression 的 Rule:** 无（INT-002~004 不适用；INT-001 无行为变化）  
36. **Intervention 是否保住 CASE-001 原能力:** **是**  
37. **允许准备 CASE-XBRL-003:** **是**  
38. **STEP 05 是否可关闭:** **否**（CASE-003 尚未 Cold Validation）  
39. **最终 Decision:** **REGRESSION_PASS**

---

## Intervention Applicability (CASE-001)

| Rule | Applicable | Effect |
|------|------------|--------|
| INT-001 Atom Layer | Yes | 无变化 — Baseline 已分层 |
| INT-002 Instance Chain | No | 无 instance ADD |
| INT-003 Table ADD | No | MODIFY 非 ADD |
| INT-004 Mount vs Chain | No | 无 export ADD |

---

## Artifacts

```
intervention-v0.1-regression-eval/
├── eval-manifest.yaml
├── baseline-scorecard.yaml
├── regression-scorecard.yaml
├── impact-regression-item-matrix.md
├── regression-delta.yaml
├── baseline-correct-preservation.yaml
├── regression-failure-analysis.yaml
├── regression-attribution.yaml
├── regression-consistency-matrix.md
├── release-decision.yaml
└── IMPACT-INTERVENTION-REGRESSION-REPORT.md
```

---

**Note:** REGRESSION_PASS ≠ Capability Released. CASE-002 remains `development_case`. CASE-003 remains `reserved_for_cold_validation`.
