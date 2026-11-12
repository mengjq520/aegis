# Expanded XBRL Planning Cold Case Pool Report — STEP 06-U1

**Expanded:** 2026-09-20  
**Status:** POOL_EXPANDED_READY_FOR_RESELECTION

---

## 1. 为什么扩池？

STEP 06-U 结果 **NO_ELIGIBLE_CASE**：原 8 候选中 6 个 Planning CLEAN，但最高分 **77 < Frozen Gate 85**。需扩大真实历史来源，**不降低标准**。

## 2–4. 原池与发现规模

| Metric | Value |
|--------|-------|
| 原 Candidate Pool | 8 |
| 原 Eligible (score≥85) | 0 |
| 本次检查来源 | 4（Git / L0池 / CASE_CANDIDATES / Registry） |
| 原始需求发现 | ~45 unique tasks |
| 去重后新增 Canonical Case | **8** (CASE-XBRL-004~011) |

## 5–14. Evidence 统计

| Metric | Count |
|--------|------:|
| Synthetic Case | **0** |
| Accepted Result Available | 15 |
| Baseline Reconstructable | 15 |
| Planning Cutoff Reconstructable | 14 |
| Final Implementation Evidence | 15 |
| Upstream 已存在 | 0（新 Case 均未建四层） |
| Upstream 可重建 | 15 |

## 15–21. 污染与状态

| Status | Count |
|--------|------:|
| CLEAN | 14 |
| PARTIAL (review) | 2 |
| CONTAMINATED | 1 (CASE-003, excluded) |
| PRE_ELIGIBLE | **13** |
| PARTIAL_REVIEW_REQUIRED | 2 |
| INELIGIBLE | 3 |
| DUPLICATE family | 1 |

## 22–24. 永久排除

| Case | Excluded | Reason |
|------|----------|--------|
| CASE-XBRL-001 | **true** | v0.2 Regression |
| CASE-XBRL-002 | **true** | Planning Development |
| v0.1 Cold (CASE-XBRL-003) | **true** | v0.2 全生命周期开发 |

## 25–27. 污染审查

- 新 v0.2 Development Exposure Case：**无**
- Semantic Contamination Review：**完成**
- String Match Only：**false**

## 28–35. 过程合规

| Check | Value |
|-------|-------|
| Final Planning Answer viewed | **false** |
| Final Patch Detail viewed | **false** |
| v0.2 tested | **false** |
| v0.2 modified | **false** |
| Selection Policy modified | **false** |
| Eligibility criteria modified | **false** |
| Rule coverage driven | **false** |
| Pass probability driven | **false** |

## 36–40. 结论

| Question | Answer |
|----------|--------|
| Pool Diversity | 12 report families; diagnostic only |
| ≥1 PRE_ELIGIBLE | **true (13)** |
| 建议重新 Selection | **true** |
| Planning Golden created | **false** |
| Cold Case selected/sealed | **false** |
| **NEXT** | **RESELECT_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_CASE** |

## 新增 Canonical Cases

| Case ID | Task | 业务摘要 |
|---------|------|----------|
| CASE-XBRL-004 | T202608311109-1 | 1376前十名股票投资明细取数 |
| CASE-XBRL-005 | T202608122361-4 | 华泰单位分红精度 |
| CASE-XBRL-006 | T202607223093-3 | 未分配利润章节继承修复 |
| CASE-XBRL-007 | T202608313342-1 | finalSettlementAccounts 边界 |
| CASE-XBRL-008 | T202608312837-1 | 上银专户前十名基金投过滤 |
| CASE-XBRL-009 | T202607210624 | 数据集入参替换修复 |
| CASE-XBRL-010 | T202608251897 | 校验器多负号修复 |
| CASE-XBRL-011 | T202608173694 | QD产品股票投资勾稽校验 |
