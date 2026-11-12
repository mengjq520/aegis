# Implementation Planning v0.2 Cold Reselection Report — STEP 06-U2

**Report Date:** 2026-09-21T08:58:00+08:00  
**Intervention Version:** 0.2.0  
**Selection Round:** 2

---

## 63-Question Checklist

### Reselection Context

| # | Question | Answer |
|---|----------|--------|
| 1 | 为什么进行了 Reselection？ | STEP 06-U 第一次 Selection 结果为 `NO_ELIGIBLE_CASE`（最高 CLEAN 分 77 < Gate 85）；U1 已扩展候选池，现执行 Round 2 正式 Reselection。 |
| 2 | 第一次 Selection 为什么 NO_ELIGIBLE_CASE？ | 原 L0 池 6 个 CLEAN 候选最高分 PCAND-V02-005 = 77，未达 Frozen Gate Total ≥ 85。 |
| 3 | U1 Expansion 是否完成？ | **是**。`POOL_EXPANDED_READY_FOR_RESELECTION`，`ready_for_reselection: true`。 |
| 4 | Expanded Pool Hash 是什么？ | `fd79cdde685404d549449b43e2f1ea0a8dbdc0da1acdb1425a506f411d91209c` |
| 5 | Expanded Pool 是否冻结？ | **是**（U1 `expanded-pool-freeze-manifest.yaml`）。 |
| 6 | 原 Selection Policy 是否保持不变？ | **是**。`selection_policy_modified: false`。 |
| 7 | Selection Policy Hash 是否一致？ | **是**。`815f306b96b0fb2c9fac49e0f1d85f2e438855fd3ddcd99dd7e4d1ba4da0356d` |
| 8 | Eligibility Gate 是否修改？ | **false** |
| 9 | Ranking Formula 是否修改？ | **false** |
| 10 | Tie Break 是否修改？ | **false** |

### Pool Statistics

| # | Question | Answer |
|---|----------|--------|
| 11 | Expanded Pool 有多少 Candidate？ | **15**（active selection pool） |
| 12 | PRE_ELIGIBLE 多少？ | **13** |
| 13 | PARTIAL_REVIEW_REQUIRED 多少？ | **3**（PCAND-V02-007 + T202608050738-1 + T202609142665） |
| 14 | INELIGIBLE 多少？ | **3**（U1 冻结：T202608312803-2、T202608050587-*、T202609101066） |
| 15 | DUPLICATE 多少？ | **1**（T202609142665 duplicate_family） |
| 16 | 正式 Eligibility 后 ELIGIBLE 多少？ | **8**（CASE-XBRL-004 ~ 011） |
| 17 | REVIEW_UNRESOLVED 多少？ | **0** |
| 18 | Planning CLEAN 多少？ | **14** |
| 19 | Planning CONTAMINATED 多少？ | **1**（CASE-XBRL-003，已排除） |

### Exclusion Verification

| # | Question | Answer |
|---|----------|--------|
| 20 | CASE-XBRL-001 是否排除？ | **是**（v0.2 regression，CONFIRMED_MATCH） |
| 21 | CASE-XBRL-002 是否排除？ | **是**（v0.1 intervention design，CONFIRMED_MATCH） |
| 22 | v0.1 原 Cold Development Case 是否排除？ | **是**（CASE-XBRL-003，CONFIRMED_MATCH + CONTAMINATED） |
| 23 | Development Exposure Index 中的 Case 是否排除？ | **是**（001/002/003 全部 CONFIRMED_MATCH） |

### Contamination & Guard

| # | Question | Answer |
|---|----------|--------|
| 24 | 是否执行 Semantic Contamination Review？ | **是**（读取 `candidate-semantic-contamination-review.yaml`） |
| 25 | 是否只做 Case ID Match？ | **false**（semantic_review: true） |
| 26 | 是否打开 Final Planning Answer？ | **false** |
| 27 | 是否打开 Final Patch Detail？ | **false** |
| 28 | 是否运行 v0.2？ | **false** |

### Eligible Set & Ranking

| # | Question | Answer |
|---|----------|--------|
| 29 | Eligible Set 是否在 Ranking 前冻结？ | **true**（`planning-v02-cold-eligible-set.yaml`） |
| 30 | Eligible Set Hash 是什么？ | `a0d8daa126304d9f78c947aa1e661f151e70711cc3f0f82031a67a9833f1ca0b` |
| 31 | Ranking Formula 是什么？ | Reality 20 + Planning Independence 20 + Golden 20 + Temporal 15 + Input 10 + Representativeness 10 + Evaluability 5 = 100 |
| 32 | 最高排名 Case 是什么？ | **CASE-XBRL-009**（94 分） |
| 33 | Selected Case 是什么？ | **CASE-XBRL-009** |
| 34 | Selection Score 是多少？ | **94** |
| 35 | Tie Break 是否使用？ | **false**（009 唯一最高分） |
| 36 | 为什么 Selected 符合 Frozen Policy？ | 通过全部 Formal Gate（Reality/Independence/CLEAN/Temporal CLEAR/Accepted STRONG）；Total 94 ≥ 85；Ranking 第一。 |

### Selection Bias

| # | Question | Answer |
|---|----------|--------|
| 37 | 是否根据 Expected Pass Probability 选择？ | **false** |
| 38 | 是否根据 v0.2 Rule Fit 选择？ | **false** |
| 39 | 是否根据 Capability Coverage 选择？ | **false** |
| 40 | 是否根据 Upstream 便利性选择？ | **false** |

### Seal & Registry

| # | Question | Answer |
|---|----------|--------|
| 41 | Selection 后是否立即 Seal？ | **true** |
| 42 | CASE Seal Hash 是什么？ | `187cd77ffebafda98551243c8c923642fe711f57dcc86dcf4cc9cd81d37d0ba3` |
| 43 | Planning Contamination 是否 CLEAN？ | **是** |
| 44 | Planning Answer Exposure 是否 NONE？ | **是** |
| 45 | v0.2 是否在 Selection 前测试？ | **false** |
| 46 | Case Registry 是否更新？ | **true** |
| 47 | Planning Role 是什么？ | `independent_cold_validation` |
| 48 | Selection 后是否切换 Case？ | **false** |

### Upstream Readiness

| # | Question | Answer |
|---|----------|--------|
| 49 | Requirement Upstream Ready 吗？ | **NEEDS_PREPARATION**（RECONSTRUCTABLE，未 accepted/frozen） |
| 50 | Diff Ready 吗？ | **NEEDS_PREPARATION** |
| 51 | Mapping Ready 吗？ | **NEEDS_PREPARATION** |
| 52 | Impact Ready 吗？ | **NEEDS_PREPARATION** |
| 53 | 是否需要 Upstream Preparation？ | **true** |
| 54 | Planning Golden 是否创建？ | **false** |
| 55 | Cold Runs 是否执行？ | **false** |
| 56 | v0.2 是否修改？ | **false** |
| 57 | STEP 06 是否仍 OPEN？ | **true** |
| 58 | STEP 07 是否允许？ | **false** |
| 59 | 下一步是什么？ | `PREPARE_SELECTED_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_UPSTREAM` |

---

## Selected Case Profile

| Field | Value |
|-------|-------|
| Case ID | CASE-XBRL-009 |
| Task | T202607210624 |
| Story | 202607210193 |
| Summary | 报告计算数据集入参替换逻辑修复（ISETFLINKED 前缀误替换） |
| Accepted Evidence | STRONG（commit 含回归测试引用） |
| Baseline Ref | git parent c2ede460ba |
| Planning Contamination | CLEAN |
| Score | 94 / 100 |

## Legacy Pool Outcome

6 个 legacy PRE_ELIGIBLE 候选（PCAND-V02-002~006, 008）因 prior score < 85 全部 **INELIGIBLE**，未进入 Ranking。PCAND-V02-007 因 temporal PARTIAL **INELIGIBLE**。

## STEP Status

```
STEP_06U2_STATUS: UPSTREAM_PREPARATION_REQUIRED
NEXT: PREPARE_SELECTED_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_UPSTREAM
```
