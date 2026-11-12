# Implementation Planning v0.2 Independent Cold Validation — Case Selection STEP 06-U

**Decision:** NO_ELIGIBLE_CASE  
**Evaluated:** 2026-09-20T17:20:00+08:00

---

## 1. 前置条件

| Check | Status |
|-------|--------|
| v0.2 Lift | **LIFT_PARTIAL**（experiment_valid=true） |
| v0.2 Regression | **REGRESSION_PASS** |
| Composite Status | **treatment_lift_accepted_regression_passed** |
| Precondition Met | **true** |
| v0.2 Runtime Hash | `daedb12429912b5ebe5fea2631c238b7fa362fa302219919cb4510a80af0a90b` |

> 注：Lift 为 LIFT_PARTIAL 而非 LIFT_ACCEPTED；Regression PASS 后 composite status 允许进入 Cold Case Selection。

---

## 2. 候选池

| Metric | Value |
|--------|-------|
| 真实候选总数 | 8 |
| 来源 | STEP 06-L0 已发现池 |
| Synthetic | 0 |

---

## 3. 排除 Case

| Case | 排除 | 原因 |
|------|------|------|
| CASE-XBRL-001 | **true** | v0.2 Regression Case |
| CASE-XBRL-002 | **true** | Planning Development / v0.1 Intervention Design |
| v0.1 原 Cold Case (CASE-XBRL-003) | **true** | 已用于 v0.2 Gap/Spec/Rule/Build/Treatment 全生命周期 |

---

## 4. 污染审查

| Check | Result |
|-------|--------|
| Semantic Contamination Review | **完成** |
| 仅 String Match | **false** |
| CLEAN | 6 |
| PARTIAL | 0 |
| CONTAMINATED | 4（含 001/002/003 + 池中 003 条目） |

v0.2 Rule Delta（IP-R01~R05）全部溯源 CASE-XBRL-003 Cold Gap，无其他 Case 语义污染。

---

## 5. Selection Policy

| Field | Value |
|-------|-------|
| Policy ID | IP-V02-COLD-SELECTION-POLICY-v1.0 |
| Frozen Before Ranking | **true** |
| Gate | Total ≥ 85, Reality PASS, Planning Independence PASS, Contamination CLEAN |
| Ranking | Reality 20 + Planning Independence 20 + Golden 20 + Temporal 15 + Input 10 + Repr 10 + Eval 5 |
| Tie Break | Score → candidate_id 字典序 → deterministic seed |

---

## 6. Selection Bias Guard

| Question | Answer |
|----------|--------|
| 读取 Final Patch Detail? | **false** |
| 读取 Final Planning Answer? | **false** |
| 选择前运行 v0.2? | **false** |
| 按 Pass Probability 选? | **false** |
| 按 Rule Coverage 选? | **false** |

---

## 7. 结果

| Field | Value |
|-------|-------|
| Selected Case | **NONE** |
| Highest CLEAN Score | PCAND-V02-005 = **77** (< 85) |
| Eligible Count | **0** |
| Case Seal | **未创建** |
| Planning Golden | **未创建** |
| v0.2 Cold Runs | **未执行** |
| v0.2 Modified | **false** |

---

## 8. 下一步

**EXPAND_REAL_XBRL_IMPLEMENTATION_PLANNING_COLD_CASE_POOL**

需要扩展真实历史 XBRL Planning Cold Case 池，寻找：
- Planning-specific CLEAN（未参与 v0.2 设计）
- Total Score ≥ 85
- Golden Reliability ≥ MEDIUM
- Temporal Cutoff CLEAR

不得放宽污染标准或降低 Gate。

---

## 9. STEP 06 / STEP 07

| Gate | Allowed |
|------|---------|
| STEP 06 Close | **false** |
| STEP 07 | **false** |
