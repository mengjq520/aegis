# SPEC — Implementation Planning Intervention v0.2 Report

> STEP 06-O | Spec Decision: **V02_SPEC_READY** | 2026-09-20

---

## Executive Summary

基于 CASE-XBRL-003 Independent Cold Validation（COLD_VALIDATION_PARTIAL, avg 83.33）的真实 Evidence，设计 Intervention v0.2 为 **v0.1 + 最小 Delta**：REFINE IP-R01/R02，ADD IP-R03/R04/R05。机制继续 **RULE**，不升级 Skill。Runtime 未实现。

---

## 62 Questions Answered

### 1–5: Why v0.2 & Source Decision

| # | Question | Answer |
|---|----------|--------|
| 1 | 为什么进入 v0.2？ | v0.1 Cold PARTIAL；4 个 CAPABILITY_GAP；2 个三 Run 系统性 P01 miss |
| 2 | Source Decision | **COLD_VALIDATION_PARTIAL** |
| 3 | Source Cold Case | **CASE-XBRL-003** |
| 4 | Experiment 有效？ | **true** |
| 5 | v0.1 Runtime Mechanism | **RULE** (IP-R01, IP-R02) |

### 6–10: v0.1 Behavior on Cold

| # | Question | Answer |
|---|----------|--------|
| 6 | v0.1 解决了哪些 Gap？ | CASE-002 possibly_impacted/unknown 主因；DetailAtom MODIFY 稳定 |
| 7 | v0.1 哪些 Rule 在 Cold 正确？ | IP-R01 DetailAtom MODIFY 3/3；IP-R02 DirectoryDto UNKNOWN 2/3 |
| 8 | v0.1 哪些 Rule 未被 Exercise？ | persistence sweep、requirement decomposition、not_impacted gate |
| 9 | v0.1 哪些 Rule 失败？ | IP-R01 interface SCR 漂移；IP-R02 table UNKNOWN 过度应用 |
| 10 | Over-correction？ | **部分存在**：Unknown inflation (1), VERIFY_ONLY inflation (1) |

### 11–20: Gap Classification

| # | Question | Answer |
|---|----------|--------|
| 11 | CAPABILITY_GAP | **4** (gap analysis) / **5** (含 over-correction refine) |
| 12 | COVERAGE_GAP | **0** |
| 13 | DATASET_GAP | **0** |
| 14 | EVALUATOR_GAP | **0** |
| 15 | UPSTREAM_ERROR | **0** |
| 16 | EXPERIMENT_GAP | **0** |
| 17 | 允许进入 v0.2 | GAP-V2-01~05 (all CAPABILITY_GAP) |
| 18 | 不允许进入 v0.2 | 无 — 无非 capability gap |
| 19 | Stable-but-Wrong | **0** (WCR=0, SBR=0) |
| 20 | Stochastic Failure | IP-CV-002 DirectoryDto P12; IP-CV-002 OTHER-INHERIT P03; IP-CV-003 instancebase P12 |

### 21–27: P-Taxonomy

| P | v0.2 处理？ | 说明 |
|---|------------|------|
| P04 | 否 | count=0 |
| P05 | 否 | count=0 |
| P06/P07/P08 | 否 | count=0 |
| P09 | 否 | count=0 |
| P12 | **是 (REFINE IP-R02)** | IP-CV-003 instancebase UNKNOWN inflation |
| P13 | 否 | count=0 |
| P18 | 否 | count=0 |
| **P01** | **是 (ADD IP-R03/R04)** | 系统性三 Run miss |
| **P03** | **是 (ADD IP-R05)** | not_impacted → VERIFY_ONLY 误标 |

### 28–33: Over-correction Analysis

| Indicator | Present? | Evidence |
|-----------|----------|----------|
| Modification Suppression | **No** | core MODIFY items mostly correct |
| Unknown Inflation | **Yes (1)** | IP-CV-003 instancebase UNKNOWN vs golden VERIFY_ONLY |
| VERIFY_ONLY Inflation | **Yes (1)** | IP-CV-002 OTHER-INHERIT VERIFY vs NO_CHANGE |
| Ordering Suppression | **No** | OAR 75% — not primary gap |
| Verification Inflation | **No** | VCR 85.7% — under not over |
| Artifact Granularity Collapse | **No** | no evidence |

### 34–38: v0.2 Rule Delta

| Operation | Rules | Why |
|-----------|-------|-----|
| KEEP (implicit in REFINE) | IP-R01, IP-R02 core | CASE-002 lift + CASE-001 regression pass |
| REFINE | IP-R01, IP-R02 | SCR drift + unknown boundary |
| ADD | IP-R03, IP-R04, IP-R05 | persistence sweep + requirement decomp + not_impacted gate |
| REMOVE | none | no rule caused regression on CASE-001 |

### 39–40: Case-specific Check

| # | Question | Answer |
|---|----------|--------|
| 39 | v0.2 Case-specific? | **false** |
| 40 | 含 Cold Case Artifact 名称？ | **false** — rules use generic evidence types |

### 41–46: Mechanism & Schema

| # | Question | Answer |
|---|----------|--------|
| 41 | v0.2 Mechanism | **RULE** |
| 42 | 为什么继续 RULE？ | Delta 为 guardrail rules，无 multi-phase procedure 依赖 |
| 43 | Schema 修改？ | **false** |
| 44 | Metric 修改？ | **false** |
| 45 | Failure Taxonomy 修改？ | **false** |
| 46 | 历史 Gate 修改？ | **false** |

### 47–50: Conflicts & Hypotheses

| # | Question | Answer |
|---|----------|--------|
| 47 | Rule Conflict | **4** pairs identified |
| 48 | 解决方式 | Evidence-driven priority (not blanket override) |
| 49 | Hypothesis | **5** testable (H-V2-01~05) |
| 50 | Regression Risk | **6** documented (RR-V2-01~06) |

### 51–57: Future Experiment

| # | Question | Answer |
|---|----------|--------|
| 51 | Treatment Case | **CASE-XBRL-003** |
| 52 | Control | **IP-CV-001/002/003** (immutable v0.1 cold runs) |
| 53 | 唯一变量 | intervention v0.1 → v0.2 |
| 54 | CASE-001 Regression | **Required** |
| 55 | 新 Cold Case | **true** (mandatory after v0.2 build+lift+regression) |
| 56 | 原 Cold Case Role | **planning_development_case** |
| 57 | 为何不能再做 v0.2 Cold | 已用于 v0.2 design — contamination |

### 58–62: Complexity & Decision

| # | Question | Answer |
|---|----------|--------|
| 58 | 复杂度增加 | v01: 2 rules → v02: 5 rules (+3 ADD, +2 REFINE) |
| 59 | Over-engineering? | **No** — 2 systematic P01 gaps justify 2 ADD rules; SCR/unknown justify REFINE |
| 60 | 值得 Build? | **Yes** — high-confidence systematic gaps, minimal delta, clear falsification |
| 61 | Spec Decision | **V02_SPEC_READY** |
| 62 | NEXT | **BUILD_IMPLEMENTATION_PLANNING_INTERVENTION_V02** |

---

## Source Metrics (release-decision.yaml)

| Metric | Value |
|--------|-------|
| average_score | 83.33 |
| IPAR | 78.12% |
| IPCR | 83.33% |
| FAR | 14.29% |
| OAR | 75.00% |
| VCR | 85.71% |
| SCR | **56.25%** |
| WCR/HCR/SBR | 0 |
| critical_failure_count | 0 |
| stable_but_wrong_count | 0 |

---

## Quality Gate Self-Check

- [x] 读取真实 Cold Decision
- [x] 无假定 PARTIAL/FAIL 原因
- [x] 读取正式 Failure/Gap Evidence
- [x] Root Cause 重新区分
- [x] 仅 CAPABILITY_GAP 进入 v0.2
- [x] 原 Cold Case 转 planning_development_case
- [x] 历史 Cold 结果未修改
- [x] v0.1 完整保留
- [x] v0.2 是 Delta 设计
- [x] Over-correction 已分析
- [x] Runtime Mechanism 重新评估 — RULE
- [x] Traceability 100%
- [x] Case-specific Rule Count = 0
- [x] 未实现/运行 v0.2
- [x] 未修改业务代码

---

## Artifacts

| File | Purpose |
|------|---------|
| intervention-v02-spec.yaml | Master spec |
| intervention-v01-behavior-inventory.yaml | v0.1 rule inventory |
| intervention-v02-gap-inventory.yaml | Gap inventory |
| intervention-v02-gap-clusters.yaml | Gap clusters |
| intervention-v02-behavior-contract.yaml | Behavior contract |
| intervention-v02-rule-delta.yaml | Rule delta |
| intervention-v02-rule-conflict-review.yaml | Conflict review |
| runtime-mechanism-decision-v02.yaml | Mechanism decision |
| intervention-v02-hypotheses.yaml | Testable hypotheses |
| intervention-v02-regression-risks.yaml | Regression risks |
| intervention-v02-experiment-plan.yaml | Future experiment chain |
| intervention-v02-traceability.yaml | Full traceability |
