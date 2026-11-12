# v0.3 Risk Analysis

**Analysis ID:** IP-V03-RISK-ANALYSIS-v1  
**Date:** 2026-09-21

---

## Risk Register

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R-V03-01 | **Capability Regression** — v0.3 breaks CASE-001 | Medium | High | Mandatory REGRESSION_PASS gate; preserve v0.2 rules explicitly |
| R-V03-02 | **Over Generalization** — boundary rules over-apply MODIFY | Medium | High | CONSERVATIVE_DEFAULT constraint; P12 monitoring; UCR gate |
| R-V03-03 | **Evidence Leakage** — cold case in rule design | Low | Critical | Cold case selection after build; contamination seal; leakage policy |
| R-V03-04 | **Evaluation Drift** — SCR masks stable-wrong | Medium | Medium | SBR as blocking metric; FC-V03-01 explicit |
| R-V03-05 | **Complexity Increase** — too many boundary rules | Medium | Medium | Evidence-weighted unified framework vs rule stacking; secondary track deferred |
| R-V03-06 | **Scope Creep** — RD-V03-002/003 block primary | Medium | Medium | Primary/secondary scope split in success criteria |
| R-V03-07 | **Hypothesis Unfalsifiable** — boundary review unfalsifiable | Low | Medium | Concrete P04/P12/SBR metrics; 3-run consistency |
| R-V03-08 | **v0.2 Accidental Modification** | Low | Critical | Hash check; spec phase no build |

---

## Risk Detail

### R-V03-01 Capability Regression

v0.2 在 CASE-001 得分 99。v0.3 若 refine IP-R01/R02 可能意外改变 baseline 行为。  
**Mitigation:** Regression 实验为 blocking gate；capability delta 明确 preserve v0.2 behaviors。

### R-V03-02 Over Generalization

修复 suppression 时可能 swing 至 excessive MODIFY。  
**Mitigation:** 双指标 gate（P04 与 P12 同时为零）；CONSERVATIVE_DEFAULT。

### R-V03-04 Evaluation Drift

v0.2 经验：SCR↑ 可伴随 UCR↓ SBR↑。  
**Mitigation:** SBR blocking；QM-V03-04 UCR no regression。

---

## Residual Risk Acceptance

| Risk | Accept for v0.3 Primary? |
|------|--------------------------|
| Secondary track incomplete | Yes — scoped release allowed |
| SCR 81→90 without full 90 | Yes — if SBR=0 and regression pass |
| Knowledge asset gap (D11) | Yes — deferred to future |

---

## Spec Phase Risk Status

| Check | Status |
|-------|--------|
| Solution prematurely designed | **No** — spec defines contract/constraints only |
| v0.2 modified | **No** |
| Agent/Prompt created | **No** |
