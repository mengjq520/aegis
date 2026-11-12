# IMPACT-INTERVENTION-LIFT-REPORT

**Evaluator:** Aegis XBRL Report Engineering — STEP 05-I  
**Case:** CASE-XBRL-002 (development_case)  
**Intervention:** xbrl-impact-analysis v0.1.0  
**Evaluated:** 2026-09-18

---

## Executive Summary

Intervention v0.1 **修复 STEP 05-G 全部 4 项 CAPABILITY_GAP**，Treatment 相对 Control 平均 **+6.0** 分，WCR 归零，零 Regression。**Decision: ACCEPTED** — 允许进入 CASE-XBRL-001 Regression 验证。

---

## Experiment Validity

| Check | Result |
|-------|--------|
| Same CASE / upstream / schema / eval contract | ✅ |
| Only planned change = Intervention v0.1 | ✅ |
| Treatment leakage (all 8 flags) | ✅ all valid |
| Experiment confounded | **false** |

---

## Score Summary

| Metric | Control | Treatment | Delta |
|--------|---------|-----------|-------|
| **Average** | 88.0 | 94.0 | **+6.0** |
| IAR | 72.2% | 88.9% | +16.7pp |
| ICR | 75.0% | 100% | +25.0pp |
| FIR | 0% | 0% | 0 |
| DPR | 91.7% | 91.7% | 0 |
| ETR | 94.4% | 94.4% | 0 |
| UCR | 100% | 100% | 0 |
| SCR | 100% | 100% | 0 |
| WCR | 11.1% | **0%** | **-11.1pp** |
| HCR | 0% | 0% | 0 |
| SBR | 0% | 0% | 0 |

---

## 31 Report Questions

1. **Control Average:** 88.0  
2. **Treatment Average:** 94.0  
3. **Lift:** +6.0  
4. **IAR Delta:** +16.7pp (0.722 → 0.889)  
5. **ICR Delta:** +25.0pp (0.750 → 1.000)  
6. **FIR Delta:** 0 (both 0%)  
7. **DPR Delta:** 0 (both 91.7%)  
8. **ETR Delta:** 0 (both 94.4%)  
9. **UCR Delta:** 0 (both 100%)  
10. **SCR Delta:** 0 (both 100%)  
11. **WCR Delta:** -11.1pp (11.1% → 0%)  
12. **HCR Delta:** 0  
13. **SBR Delta:** 0  
14. **原目标 Gap 修复:** 4/4 = **100%**  
15. **每个 Intervention 是否有效:** INT-001~004 全部 **FIXED**  
16. **FIXED Failures:** F-G2-001 (I01), F-G2-002 (I01), F-G2-003 (I04), F-G2-004 (I04)  
17. **IMPROVED:** 同上 4 项（Golden: TPL-ATOM, INSTANCE-SEL, INSTANCE-TBL, EXPORT-MOUNT）  
18. **UNCHANGED:** F-G2-005 (I03 wrong_artifact), F-G2-006 (I06 partial) — DATASET_GAP  
19. **WORSE:** 无  
20. **新 Failure:** 0  
21. **Critical Regression:** 0  
22. **High Regression:** 0  
23. **Medium Regression:** 0  
24. **Stable-but-Wrong:** Control 2 项；Treatment **0 项**  
25. **Stable-but-Wrong 变化:** 减少 2 项（100% 消除）  
26. **新增 False Impact:** 无  
27. **Dependency-as-Impact (I05):** Control/Treatment 均为 0 — N/A  
28. **Verification-only 识别:** 维持正确（EXPORT-CHAIN 等）  
29. **Unknown Calibration 恶化:** 无 — UCR 维持 100%  
30. **Artifact Hallucination:** 无新增（I12=0）  
31. **Symbol Hallucination:** 无（I13=0）  
32. **Case-specific 答案泄漏:** **false** — Skill 仅含通用规则  
33. **Lift 归因:** 高置信度归因 INT-001~004（见 lift-attribution.yaml）  
34. **Treatment 稳定性:** SCR=1.0，三 Run 均为 94，**不低于 Control**  
35. **CASE-001 Regression 允许:** **true**  
36. **CASE-003 Validation 允许:** **false**（须先 CASE-001 Regression）  
37. **最终 Decision:** **ACCEPTED**

---

## Target Failure Closure

| Intervention | Gap | Failure | Status |
|--------------|-----|---------|--------|
| INT-001 Atom 层探索 | GAP-CAP-001 | F-G2-001 I01 | FIXED |
| INT-002 实例创建链 | GAP-CAP-002 | F-G2-002 I01 | FIXED |
| INT-003 表级 impacted | GAP-CAP-003 | F-G2-003 I04 | FIXED |
| INT-004 Mount vs Chain | GAP-CAP-004 | F-G2-004 I04 | FIXED |

---

## Regression Matrix Summary

| Category | Count |
|----------|-------|
| IMPROVED | 4 |
| UNCHANGED_CORRECT | 12 |
| UNCHANGED_WRONG | 2 |
| REGRESSED | 0 |
| NEW_ERROR | 0 |

---

## Remaining Failures (Out of Scope)

| Failure | Taxonomy | Root Cause |
|---------|----------|------------|
| F-G2-005 AUTO-CONFIG | I03 | DATASET_GAP |
| F-G2-006 INST-FIELDS | I06 | DATASET_GAP |

---

## Acceptance Criteria

| Criterion | Met |
|-----------|-----|
| Target gaps fixed | ✅ |
| Positive lift | ✅ |
| Success criteria | ✅ |
| No critical/high regression | ✅ |
| WCR not worsened | ✅ |
| HCR=0, SBR=0, FIR=0 | ✅ |
| No case leakage | ✅ |

---

## Artifacts

```
intervention-v0.1-eval/
├── eval-manifest.yaml
├── control-scorecard.yaml
├── treatment-scorecard.yaml
├── intervention-lift.yaml
├── target-failure-closure-matrix.md
├── intervention-regression-matrix.md
├── impact-consistency-comparison.md
├── lift-attribution.yaml
├── remaining-failure-analysis.yaml
├── release-decision.yaml
└── IMPACT-INTERVENTION-LIFT-REPORT.md
```

---

**Note:** ACCEPTED ≠ Capability Released ≠ Generalization Passed. CASE-002 remains `development_case`.
