# v0.3 Failure Mining Report — Gap Discovery

**Report ID:** IP-V03-FAILURE-MINING-v1  
**Phase:** STEP 07-B  
**Date:** 2026-09-21  
**Source:** v0.2 validation chain + evaluator failure records (no v0.2 modification)

---

## 1. v0.2 Validated Capability Summary

| Validation | Case / Family | Decision | Score |
|------------|---------------|----------|-------|
| Regression | TF-01 CASE-XBRL-001 | REGRESSION_PASS | 99.0 |
| Treatment Lift | TF-03 CASE-XBRL-003 | LIFT_PARTIAL | 83.33→89.50 |
| Generalization | TF-02 CASE-XBRL-002 | GENERALIZATION_PARTIAL | 95.0 |
| Independent Cold | TF-01 CASE-XBRL-009 | COLD_VALIDATED_PASS | 99.0 |

---

## 2. Failure Patterns

| Pattern ID | Taxonomy | Frequency | Impact | v0.2 Supported? |
|------------|----------|-----------|--------|-----------------|
| FP-01 | Modification Suppression (P04/SBR) | 3/3 runs TF-03 | 漏规划 MODIFY，下游编码遗漏 | **No** — stable-wrong |
| FP-02 | Excessive Certainty (P12) | 2/3 runs TF-03 | 错误 MODIFY，多余编码成本 | **No** — over-correction |
| FP-03 | VERIFY inflation on not_impacted (P03) | 1/3 runs TF-03 | 虚假验证 CU | **Partial** — IP-R05 |
| FP-04 | Cross-run action drift (SCR) | TF-02 3/3; TF-03 improved 56→81% | 规划不可重复 | **Partial** |
| FP-05 | Systematic verification omission (P01) | 3/3 v0.1 TF-03 | 遗漏 companion/validation CU | **Yes** — closed v0.2 |
| FP-06 | possibly_impacted MODIFY/VERIFY instability | TF-02 3/3 | ADD 型任务 action 漂移 | **No** |
| FP-07 | Metric masking stable-wrong | TF-03 lift | SCR↑ UCR↓ SBR↑ | **N/A** — eval gap |

---

## 3. Success Patterns (v0.2 Supported)

| Pattern | Task Family | Evidence |
|---------|-------------|----------|
| SP-01 Bounded bug-fix planning | TF-01 | CASE-009 score 99, 0 failures |
| SP-02 Regression preservation | TF-01 | CASE-001 delta 0 |
| SP-03 Mapper companion sweep | TF-03 | GAP-V2-01 CLOSED |
| SP-04 Requirement verification decomposition | TF-03 | GAP-V2-02 CLOSED |
| SP-05 Guardrail compliance | TF-01 | No P04 overreach on CASE-001 |

---

## 4. Boundary vs Failure Mapping

| Condition | Outcome | Maps to Gap |
|-----------|---------|-------------|
| 输入完整 + 范围有限 + 单模块 | Stable PASS | — |
| 输入完整 + inherit 多层 | LIFT_PARTIAL + stable-wrong | GAP-D01, D02, D06, D07 |
| ADD/CONFIGURE 型 | SCR failure | GAP-D04 |
| 单一 cold 形态 | Pass but coverage gap | GAP-D05 |

---

## 5. Failure Mining Conclusion

v0.2 **validated** but **not universally capable**. Primary failure concentration: **TF-03 inherit workflow** unknown boundary dual failure. Secondary: **TF-02 ADD** cross-run instability. TF-01 bounded fix: **fully supported**.
