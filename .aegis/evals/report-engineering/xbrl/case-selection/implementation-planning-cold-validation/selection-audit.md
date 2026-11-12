# Planning Cold Validation Case Selection Audit — STEP 06-L0

**Audited:** 2026-09-20

## 28 Questions

| # | Question | Answer |
|---|----------|--------|
| 1 | 候选池共有多少真实 Case？ | **8**（来自 STEP 05-L0 真实历史池，0 Synthetic） |
| 2 | 多少 Eligible？ | **1** (PCAND-001) |
| 3 | 多少被排除？ | **7**（Score<85 或 Gate 未过） |
| 4 | CASE-XBRL-003 是否参与候选？ | **是** (PCAND-001) |
| 5 | CASE-XBRL-003 是否 Planning Clean？ | **是** — CLEAN |
| 6 | Impact 阶段使用 CASE-003 是否造成 Planning 污染？ | **否** — Impact ≠ Planning contamination |
| 7 | 是否看过候选最终 Planning 答案？ | **否** |
| 8 | 是否详细查看过 Final Patch？ | **否** — 仅确认 evidence 存在 |
| 9 | Selection Policy 是否先于答案查看冻结？ | **是** — 2026-09-20T14:27:00+08:00 |
| 10 | 是否测试 Intervention 后再选择？ | **否** |
| 11 | 是否存在「挑容易题」？ | **否** — 无 Pass Probability / Easy Case 因子 |
| 12 | 是否存在「故意挑 Stress Case」？ | **否** |
| 13 | 是否使用 Expected AI Success 排序？ | **否** |
| 14 | Golden 是否可靠？ | **是** — HIGH（accepted implementation 存在，Planning Golden 待 L1） |
| 15 | Baseline 是否存在？ | **是** — git commit `2208a8bb…` |
| 16 | Planning Temporal Cutoff 是否可重建？ | **是** — CLEAR |
| 17 | Requirement 是否真实？ | **是** — story 202604273090 |
| 18 | Accepted Result 是否真实存在？ | **是** |
| 19 | 选中 Case 是否与 001/002 实质独立？ | **是** |
| 20 | 是否参与 STEP 06 Contract 设计？ | **否** |
| 21 | 是否参与 STEP 06 Gap Analysis？ | **否** |
| 22 | 是否参与 Intervention 设计？ | **否** |
| 23 | 是否参与 Regression 设计？ | **否** |
| 24 | Case-specific 答案是否进入 Runtime Intervention？ | **否** |
| 25 | Case 是否已经 Seal？ | **是** — `CASE-XBRL-003/implementation-planning/CASE-SEAL.yaml` |
| 26 | Seal 之后是否允许因低分换 Case？ | **否** — 仅 DATA_INVALID/CONTAMINATION 等 |
| 27 | Selected Case Upstream 是否 Ready？ | **部分** — Req/Diff/Mapping READY；Impact MISSING_ACCEPTED |
| 28 | 下一步是什么？ | **PREPARE_SELECTED_IMPLEMENTATION_PLANNING_UPSTREAM** |

## Selection Bias Check

- ✅ Policy frozen before scoring
- ✅ No intervention test on candidates
- ✅ No final planning answer extraction
- ✅ No skill fit / pass probability in ranking
- ✅ CASE-003 not auto-excluded due to Impact use
- ✅ CASE-003 not auto-selected without scoring (score 92 vs others <85)

## Why PCAND-001

按 Frozen Policy 自然排序唯一通过 Gate 的候选：真实历史、Planning 独立、Golden 可靠、Temporal 清晰、代表 instance-inherit + workflow 类常见需求。非因与 CASE-002 相似或 Intervention 擅长而选。
