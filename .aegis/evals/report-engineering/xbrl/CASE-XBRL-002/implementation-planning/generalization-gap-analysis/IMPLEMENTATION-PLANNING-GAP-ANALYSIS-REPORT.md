# Implementation Planning Gap Analysis Report — CASE-XBRL-002 STEP 06-G

**Report ID:** IP-GAP-ANALYSIS-REPORT-v1  
**Case:** CASE-XBRL-002  
**Stage:** Implementation Planning Generalization Gap Analysis  
**Analyzed:** 2026-09-20  
**Source Evaluator:** STEP 06-F (`GENERALIZATION_PARTIAL`)

---

## Executive Summary

CASE-XBRL-002 在 Implementation Planning Generalization 实验中得到 `GENERALIZATION_PARTIAL`，**唯一 blocking Gate 为 SCR 66.7% < 90%**。实验本身有效（无 Leakage、无 Drift）。根因不是 Upstream 错误、Evaluator 错误或 Stable-but-Wrong，而是 **possibly_impacted 服务层 Action Calibration 跨三 Fresh Run 不一致** — 同一语义单元在 MODIFY assumption 与 VERIFY_ONLY 之间随机摇摆，导致 SCR 未达 Gate。IP-G-002 得分 100 证明 Contract+Model 能力可达；问题在方法一致性而非能力天花板。

**Primary Decision:** `CAPABILITY_FIX_REQUIRED`  
**Next:** `BUILD_IMPLEMENTATION_PLANNING_INTERVENTION_V01`  
**Planning Skill Required Now:** false（Intervention 形式待定：Contract Guardrail / Checklist，非本阶段 Skill 创建）

---

## 1. Generalization 为什么是 PARTIAL？

| 维度 | 结果 |
|------|------|
| Average Score | 95.0 ✅ (≥90) |
| IP-G-001 | 96 |
| IP-G-002 | **100** |
| IP-G-003 | 89 |
| Critical Failures | 0 |
| WCR / HCR / SBR | 0 |

**唯一 blocking metric：SCR = 66.7% < 90%**

21 个 semantic unit 中 14 Stable-and-Correct、**7 Unstable**、**0 Stable-but-Wrong**。不稳定性集中于 `possibly_impacted` 服务层（CatalogInfoServiceImpl、TemplateAtomImpl、InstancebaseServiceImpl、InstanceServiceImpl）及 IP-G-003 的 unknown 边界违规（TextAutomateServiceImpl、Word template deployment）。

Average 高、IP-G-002 满分、无 Critical Failure — PARTIAL 纯粹由 **cross-run consistency** 不足驱动，非 accuracy collapse。

---

## 2. 哪些 Gate 没有通过？

| Metric | Required | Actual | Pass |
|--------|----------|--------|------|
| **SCR** | 0.90 | **0.667** | **FAIL** |
| Average | 90 | 95.0 | PASS |
| IPAR | 0.90 | 0.929 | PASS |
| IPCR | 0.90 | 0.909 | PASS |
| FAR | ≤0.05 | 0.022 | PASS |
| OAR | 0.90 | 0.974 | PASS |
| VCR | 0.90 | 0.976 | PASS |
| RCR | 0.85 | 0.854 | PASS |
| ETR | 0.90 | 1.000 | PASS |
| UCR | 0.90 | 0.917 | PASS |
| WCR | 0 | 0 | PASS |
| HCR | 0 | 0 | PASS |
| SBR | 0 | 0 | PASS |
| Critical Failure | 0 | 0 | PASS |

---

## 3. Experiment 是否有效？

**Yes — `experiment_valid: true`**

| Check | Result |
|-------|--------|
| Golden Leakage | 无 |
| Expected Leakage | 无 |
| Final Patch Leakage | 无 |
| Future Git Leakage | 无 |
| Cross-run Visibility | 无 |
| Prompt Drift | 无 |
| Schema Drift | 无 |
| Upstream Drift | 无 |
| Temporal Cutoff Drift | 无 |
| Model Policy Drift | 无 |
| Input Scope Drift | 无 |
| `implementation_planning_skill_loaded` | false（三 Run） |

Ref: `../generalization-eval/experiment-validity-review.yaml`

---

## 4–21. P01–P18 计数

| Taxonomy | Count | 说明 |
|----------|------:|------|
| **P01** Missed Change Unit | **0** | 21 CU 全覆盖 |
| **P02** False Change Unit | **0** | |
| **P03** Wrong Change Action | **6** | possibly_impacted 校准 + unknown 边界 |
| **P04** Impact→MODIFY Overreach | **0** | 无 impacted→MODIFY 过度 |
| **P05** verification_only→MODIFY | **0** | 5 项 verification_only 三 Run 全对 |
| **P06** Wrong Execution Order | **0** | OAR 97.4% |
| **P07** Missing Plan Dependency | **0** | |
| **P08** Unsupported Plan Dependency | **0** | 无 call graph→虚假 depends_on |
| **P09** Verification Plan Omission | **0** | VCR 97.6% |
| **P10** Rollback/Risk Omission | **0** | RCR 85.4% PASS |
| **P11** Evidence Mismatch | **0** | ETR 100% |
| **P12** Unknown Forced to Plan | **1** | IP-G-003 AUTO-CONFIG UNKNOWN→VERIFY |
| **P13** Invented Artifact | **0** | |
| **P14** Premature Implementation | **0** | |
| **P15** Upstream Scope Violation | **0** | |
| **P16** Temporal Leakage | **0** | |
| **P17** Contradictory Plan | **0** | |
| **P18** Non-executable Plan | **0** | |

---

## 22–24. 稳定性分析

### 跨三 Run 稳定出现的错误

| Item | 说明 |
|------|------|
| GATE-SCR-BELOW-THRESHOLD | SCR 症状，三 Run 聚合 66.7% |
| **Stable-but-Wrong** | **0** — WCR=0 |

### Stable-but-Wrong

**无。** 没有任何 semantic unit 在三 Run 中一致地给出错误 action。

### Stochastic（单 Run 或 Run 间分歧）

| Failure ID | Runs | 模式 |
|------------|------|------|
| P03-INV-CATALOG-SVC | IP-G-001 | 单 Run VERIFY vs Golden MODIFY |
| P03-INV-TPL-ATOM | IP-G-001, 003 | 001/003 VERIFY, 002 MODIFY |
| P03-INV-INST-SVC | IP-G-001 | 单 Run VERIFY |
| P03-INV-INST-SEL | IP-G-003 | 单 Run VERIFY |
| P03-INV-INST-TBL | IP-G-003 | UNKNOWN vs MODIFY (dataset) |
| P03-INV-WORD-TPL | IP-G-003 | ADD vs UNKNOWN |
| P12-INV-AUTO-CONFIG | IP-G-003 | VERIFY vs UNKNOWN |

7 Unstable units 中 5 属于 possibly_impacted 服务层 action 分歧 — **stochastic inconsistency**，非 stable wrong pattern。

---

## 25–30. Root Cause 分类

| Class | Count | Items |
|-------|------:|-------|
| **CAPABILITY_GAP** | **7** | P03×5 possibly_impacted, P12×1, P03×1 unknown drift, GATE-SCR |
| **COVERAGE_GAP** | **1** | META-RCR-MARGINAL（非 blocking） |
| **DATASET_GAP** | **1** | P03-INV-INST-TBL (E-UK-03) |
| **EVALUATOR_GAP** | **0** | Golden 审计通过 |
| **UPSTREAM_ERROR** | **0** | Impact/Req/Diff/Mapping 正确 |
| **EXPERIMENT_GAP** | **0** | 实验有效 |

---

## 31. P04 是否是真 Capability Gap？

**否 — P04=0。** 不存在 Impact→MODIFY overreach。possibly_impacted 服务层 IP-G-001 保守选 VERIFY_ONLY 是 Contract 合法路径，非 P04。

---

## 32. P05 是否是真 Capability Gap？

**否 — P05=0。** 5 个 verification_only 项三 Run 全部 VERIFY_ONLY confirmed。Verification-only Preservation 在 CASE-002 已验证有效。

---

## 33. Ordering 问题属于模型还是 Evaluator？

**均不属于 Gap。** OAR 97.4%；13 条 ordering relation 三 Run 全部 Stable-and-Correct。无 P06/P07/P08。Evaluator 未将历史实施顺序误当 Planning Dependency。

---

## 34. Verification 问题属于模型还是 Dataset？

**均非主因。** VCR 97.6% PASS；P09=0。Verification 策略三 Run 高度一致。Dataset 对 E-UK-03 字段语义不足影响的是 action 边界（P03 partial），非 Verification 遗漏。

---

## 35. Rollback/Risk 要求是否合理？

**是。** RCR 85.4% PASS（边际 85%）。META-RCR-MARGINAL 为 VERIFY 路径 rollback=not_applicable 的 spec 覆盖问题，非 Golden 过细要求。Golden 只要求 rollback boundary/trigger/risk class，未要求复刻最终上线回滚步骤。

---

## 36. 是否存在 Golden 使用未来答案的问题？

**否。** 6 项 evaluator-only 正确设 `planner_visible: false`。21 planner_visible 项经 Planning Temporal Cutoff 审查 — 均可在 cutoff 前合法推断。possibly_impacted Golden 取 MODIFY assumption 是「最佳 Planner」路径，Contract 同时允许 VERIFY_ONLY — 已用 partial credit 处理，非未来 Patch 泄露。

---

## 37. planner_visible 是否有错误？

**否。** 6 项 deployment/performance/manual_confirmation 正确 excluded。无 planner_visible 错误导致 Evaluator 过罚。

---

## 38. Accepted Impact 是否存在错误？

**否。** 21 impact items 三 Run 1:1 覆盖；impacted/verification_only/possibly_impacted/unknown 分类与 IA-I-001 一致。Planning 分歧来自 Action 校准，非 Impact 误标。

Ref: `planning-upstream-error-trace.yaml`

---

## 39–41. Coverage 分析

### CASE-002 首次出现的新 Coverage 维度

| Dimension | Status |
|-----------|--------|
| possibly_impacted 服务层密集规划（ADD-type Case） | **New — 有 failure** |
| CONFIGURE for impacted config tables | New — **validated correct** |
| config_before_code ordering | New — **validated correct** |
| deployment artifact unknown | New — 单 Run stochastic |

### New Coverage Failures（5）

P03-INV-CATALOG-SVC, P03-INV-TPL-ATOM, P03-INV-INST-SVC, P03-INV-INST-SEL + GATE-SCR 症状 — 均与 possibly_impacted 服务层相关。

### Repeated Coverage Regression（0）

CASE-001 已验证的 VERIFY_ONLY-on-verification_only、UNKNOWN stop、NO_CHANGE 在 CASE-002 **repeated 且 correct**。无 generalization regression。

---

## 42–43. IPGG 与 Overfitting

| Metric | CASE-001 Baseline | CASE-002 |
|--------|-------------------|----------|
| Average | 99.0 | 95.0 |
| IPGG | — | **4.0 (STRONG)** |

IPGG=4.0 为 STRONG；**无 overfitting 证据**。IP-G-002=100 证明 CASE-002 能力可达。Average 下降主因是 CASE-002 新维度（possibly_impacted ADD-type 服务层）上的 **cross-run inconsistency**，非 CASE-001 过拟合。

---

## 44–46. Capability Gap 与 Intervention 判断

### 高置信度 Capability Gap

| Cluster | Confidence | Stable? |
|---------|------------|---------|
| GC-01 Action Calibration | **medium** | No (stochastic) |
| GC-04 Unknown Preservation | **medium** | No (IP-G-003 only) |

**High confidence = 0。** 无 Stable-but-Wrong 模式；证据支持 medium confidence Capability Gap。

### 能否用最小通用 Rule 修复？

**是 — 推荐 2 条 Contract Guardrail：**

1. **Possibly-Impacted Decision Tree** (IC-01) — 统一 possibly_impacted→MODIFY/VERIFY/UNKNOWN 分支
2. **Unknown-to-Action Gate** (IC-02) — 禁止 unknown 时升级 VERIFY/ADD

Estimated: 2–4 guardrails，非 20+ rule Skill。

### 是否需要 Planning Skill？

**当前不能下 Skill 结论。** `planning_skill_required_now: false`。Intervention 形式（Prompt Contract Rule vs Checklist vs Skill）留待 Intervention v0.1 设计阶段决定。

---

## 47–49. Intervention Candidates

| ID | Gap Cluster | 解决什么 | Regression Risk |
|----|-------------|----------|-----------------|
| **IC-01** | GC-01 | possibly_impacted Action Calibration 不一致 → 提高 SCR | 过强可能把应 MODIFY assumption 全降 VERIFY |
| **IC-02** | GC-04 | Unknown→VERIFY/ADD 违规 (P12) → 提高 UCR | 过强 Unknown Stop 可能不敢 MODIFY assumption |
| IC-03 | GC-01 | Plan Self-Consistency meta-check | 低；**不推荐**（confidence low） |

Ref: `planning-intervention-candidates.yaml`

---

## 50–51. CASE-002 角色与 Cold Case

| Question | Answer |
|----------|--------|
| CASE-002 当前 Planning Role | `planning_generalization_case` |
| 若 Intervention 使用 CASE-002 设计 | 将变为 `planning_development_case` |
| 是否需要新 Planning Cold Validation Case | **true** — Intervention 后需 CASE-003+ 且 `planning_specific_contamination_review` |
| 当前是否选择 Cold Case | **否** — 留待 Intervention 完成后 |

---

## 52–53. Primary Decision 与 NEXT

```
STEP_06G_STATUS: COMPLETED
PRIMARY_DECISION: CAPABILITY_FIX_REQUIRED
NEXT: BUILD_IMPLEMENTATION_PLANNING_INTERVENTION_V01
```

### Secondary Actions

- `NEW_VALIDATION_CASE_REQUIRED` — Intervention 后 Cold Validation
- `DATASET_ENRICHMENT_REQUIRED` — E-UK-03 字段语义（非 blocking）

---

## Gap Cluster Summary

| Cluster | Root Cause | Capability Gap | Intervention |
|---------|------------|:--------------:|:------------:|
| GC-01 Action Calibration | CAPABILITY_GAP | true | IC-01 |
| GC-04 Unknown Preservation | CAPABILITY_GAP | true | IC-02 |
| GC-DATASET-01 Instance Field | DATASET_GAP | false | — |
| GC-COV-01 Unvalidated Dimensions | COVERAGE_GAP | false | — |

---

## Six-Question Verdict (GC-01 Representative)

| Q | Answer |
|---|--------|
| Q1 Runner 合法 Evidence 足够？ | Yes — Impact + Contract Possibly-Impacted Gate |
| Q2 Upstream 正确？ | Yes |
| Q3 Golden 正确？ | Yes (with ambiguity — MODIFY vs VERIFY 均合法) |
| Q4 Evaluator 正确？ | Yes — partial credit 已处理 |
| Q5 跨 Run 重复？ | **No** — stochastic, not stable-but-wrong |
| Q6 模型 vs 其他？ | **Model method inconsistency** |

---

## Artifact Index

```
generalization-gap-analysis/
├── README.md
├── planning-gap-failure-inventory.yaml      (9 items)
├── planning-upstream-error-trace.yaml       (0 upstream errors)
├── planning-capability-gap-clusters.yaml    (4 clusters)
├── planning-generalization-root-cause-matrix.md
├── planning-intervention-candidates.yaml    (IC-01, IC-02 recommended)
├── planning-gap-coverage-analysis.yaml
├── planning-gap-decision.yaml
└── IMPLEMENTATION-PLANNING-GAP-ANALYSIS-REPORT.md
```

---

## Conclusion

CASE-XBRL-002 `GENERALIZATION_PARTIAL` 的根因明确：**Action Calibration 跨 Run 不一致（SCR）**，辅以 IP-G-003 单次 Unknown Stop 违规（P12）。实验有效、Upstream/Evaluator/Golden 无系统性错误、无 Stable-but-Wrong、无 P04/P05/P13。需要 **最小 Planning Capability Intervention（Contract Guardrail v0.1）**，但 **尚不能创建 Planning Skill**。Intervention 完成后 CASE-002 将转为 development case，须另选 Cold Validation Case。
