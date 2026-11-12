# Implementation Planning v0.2 Cold Upstream Preparation Report — STEP 06-V

**Report Date:** 2026-09-21T09:05:00+08:00  
**Case:** CASE-XBRL-009  
**Intervention:** v0.2.0

---

## 16-Question Checklist

| # | Question | Answer |
|---|----------|--------|
| 1 | Selected Case 是什么？ | **CASE-XBRL-009**（T202607210624 / 202607210193 — 报告计算数据集入参替换逻辑修复） |
| 2 | Case Seal 是否有效？ | **VALID** — sealed=true, hash `187cd77f...` 与 reselection-freeze-manifest 一致 |
| 3 | Planning Contamination 是否 CLEAN？ | **是** |
| 4 | Requirement 是否 Ready？ | **READY** |
| 5 | Diff 是否 Ready？ | **READY** |
| 6 | Mapping 是否 Ready？ | **READY** |
| 7 | Impact 是否 Ready？ | **READY** |
| 8 | 四层 Hash 是什么？ | Req `67cd48d2...` · Diff `bdbbca96...` · Map `7e9d6753...` · Impact `e610c629...` |
| 9 | Temporal Cutoff 是什么？ | `c2ede460ba12e792a3474a9596b4f5e7a9034da7`（2026-09-04T15:39:12+08:00） |
| 10 | 是否存在 Cutoff 之后 Evidence？ | **否** — fix commit 修改方案未纳入 Input |
| 11 | 是否包含 Final Implementation？ | **false** |
| 12 | 是否包含 Golden？ | **false** |
| 13 | 是否包含 Expected Plan？ | **false** |
| 14 | 是否存在 Planning Leakage？ | **false** |
| 15 | 是否需要 Evidence Reconstruction？ | **false** |
| 16 | 是否 Ready 进入 Cold Validation Preparation？ | **true** |

---

## Evidence Sources Used

| Layer | Primary Sources |
|-------|-----------------|
| Requirement | Git commit 业务问题描述（T202607210624 header）；Expanded Pool 元数据 |
| Diff | Requirement RQ-01 推导的报表层行为变化 |
| Mapping | Baseline TbFundAssistantMapper ISETF/ISETFLINKED 列；baseline ReplaceUtil @-token 模式 |
| Impact | Baseline ReplaceUtil.replaceDataSetParam / replaceDataSetVars 存在性；Mapping 绑定关系 |

## Excluded Sources

- Fix commit patch diff 内容
- Final Implementation 方案细节（ReplaceUtil 修改策略、回归测试新增）
- Planning Golden / Expected Action
- v0.2 Runtime 执行结果

## STEP Status

```
STEP_06V_STATUS: UPSTREAM_READY
NEXT: PREPARE_IMPLEMENTATION_PLANNING_INTERVENTION_V02_COLD_VALIDATION_EVALUATOR
```
