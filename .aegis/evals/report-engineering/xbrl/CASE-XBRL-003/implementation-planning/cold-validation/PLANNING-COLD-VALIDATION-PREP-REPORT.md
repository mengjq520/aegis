# Planning Cold Validation Preparation Report — CASE-XBRL-003

> STEP 06-L2 | Independent Cold Validation Experiment Prep & Freeze
> Generated: 2026-09-20T15:09:00+08:00

---

## Executive Summary

| Item | Value |
|------|-------|
| STEP_06L2_STATUS | **READY** |
| SELECTED_CASE | CASE-XBRL-003 |
| PLANNING_ROLE | INDEPENDENT_COLD_VALIDATION |
| INTERVENTION_VERSION | 0.1.0 |
| RUNTIME_MECHANISM | RULE |
| NEXT | RUN_SELECTED_IMPLEMENTATION_PLANNING_COLD_VALIDATION |

---

## 50-Question Checklist

| # | Question | Answer |
|---|----------|--------|
| 1 | Selected Case 是什么？ | **CASE-XBRL-003** (PCAND-001, req 202604273090, T202608312679-2) |
| 2 | Planning CASE-SEAL 是否有效？ | **YES** — sealed=true, all contamination flags PASS |
| 3 | Planning Contamination 是否仍为 PASS？ | **YES** |
| 4 | Requirement 是否 Accepted？ | **YES** — status=accepted, frozen |
| 5 | Diff 是否 Accepted？ | **YES** — status=accepted, frozen |
| 6 | Mapping 是否 Accepted？ | **YES** — status=accepted, frozen |
| 7 | Impact 是否 Accepted？ | **YES** — status=accepted, frozen_at L1 |
| 8 | 四个 Upstream Hash 是什么？ | req=`c9b8a9b0…eed240` diff=`98fdede6…608f7` map=`af941333…c40206` impact=`78a8d12d…89230` |
| 9 | 是否发生 Upstream Drift？ | **NO** — artifact_hash 与 L1 freeze 一致 |
| 10 | Planning Answer Exposure 是否仍为 NONE？ | **YES** |
| 11 | Intervention 版本？ | **0.1.0** |
| 12 | Runtime Mechanism？ | **RULE** |
| 13 | Intervention Hash 是否与 Regression PASS 一致？ | **YES** — `e9b57522…5ebe3` |
| 14 | 是否修改 Intervention？ | **NO** |
| 15 | Planning Temporal Cutoff 是什么？ | git commit `2208a8bbf79b9917f1ccb8a4875c770784f0f360` |
| 16 | Cutoff 是否可证明？ | **YES** — baseline before feature commits 0e22b420 / 1bf1383899 |
| 17 | Golden Change Unit 总数？ | **21** |
| 18 | planner_visible 数量？ | **16** |
| 19 | planner_visible:false 数量？ | **5** |
| 20 | MODIFY 数量？ | **5** |
| 21 | ADD 数量？ | **0** |
| 22 | DELETE 数量？ | **0** |
| 23 | CONFIGURE 数量？ | **0** |
| 24 | MIGRATE 数量？ | **0** |
| 25 | VERIFY_ONLY 数量？ | **6** |
| 26 | NO_CHANGE 数量？ | **3** |
| 27 | UNKNOWN 数量？ | **1** |
| 28 | OUT_OF_SCOPE 数量？ | **0** |
| 29 | Ordering Relation 数量？ | **8** (evaluable) |
| 30 | Parallelization 数量？ | **3** |
| 31 | Verification Item 数量？ | **14** |
| 32 | Rollback/Risk Item 数量？ | **7** |
| 33 | Critical Golden Item 数量？ | **5** |
| 34 | Golden 是否只是 Final Patch Inventory？ | **false** — methodology 基于 cutoff 可推导性 |
| 35 | 是否存在 Future Answer 污染 Golden visibility？ | **NO** — 5 项 evaluator-only 已标记 planner_visible:false |
| 36 | Eval Metrics 是否保持不变？ | **YES** — IPAR/IPCR/FAR/OAR/VCR/RCR/ETR/UCR/SCR/WCR/HCR/SBR |
| 37 | NA Policy 是否保持不变？ | **YES** — OAR/VCR/RCR/UCR NA allowed |
| 38 | Failure Taxonomy 是否保持不变？ | **YES** — P01–P18 无新增 |
| 39 | Cold Gate 是否在 Run 前冻结？ | **YES** — gate_frozen_before_cold_runs=true |
| 40 | Runner Prompt 是否 Case-agnostic？ | **YES** — 无具体 Artifact/Action/Golden 提示 |
| 41 | Leakage Policy 是否冻结？ | **YES** |
| 42 | Context Isolation 是否成立？ | **YES** — L2 Prep STOP → Fresh Runners A/B/C |
| 43 | Capability Coverage Preview 是否完成？ | **YES** |
| 44 | Freeze Manifest 是否完整？ | **YES** |
| 45 | IP-CV-001 是否执行？ | **false** |
| 46 | IP-CV-002 是否执行？ | **false** |
| 47 | IP-CV-003 是否执行？ | **false** |
| 48 | 业务代码是否修改？ | **false** |
| 49 | 是否满足真正 Cold Run 前置条件？ | **YES** |
| 50 | 下一步是什么？ | **RUN_SELECTED_IMPLEMENTATION_PLANNING_COLD_VALIDATION** |

---

## Verification Details

### CASE Seal Valid

`implementation-planning/CASE-SEAL.yaml` 全部关键字段满足：
- capability: xbrl-implementation-planning
- role: independent_cold_validation
- planning_contamination_check: PASS
- used_for_*: all false
- planning_answer_exposure: NONE
- intervention_tested_before_selection: false
- sealed: true

### Upstream Integrity

四层 canonical artifact 均 status=accepted；Impact 于 L1 BIND 自 IA-CV-001 (COLD_VALIDATION_PASS)。

### Leakage Review

`planning-upstream-leakage-review.yaml` — 全部 false；impact-analysis.yaml 无 change_action / implementation_order / final_patch_hint 等 Planning 泄漏字段。

### Intervention Regression Match

| Field | Regression PASS | Current |
|-------|-----------------|---------|
| version | 0.1.0 | 0.1.0 |
| mechanism | RULE | RULE |
| intervention_hash | e9b57522… | e9b57522… |
| runtime_asset_hash | a7ab981f… | a7ab981f… |
| rule_hashes IP-R01/R02 | a7ab981f… | a7ab981f… |

### Golden Quality

- Impact ≠ Modification 已逐 Item 审查
- verification_only → VERIFY_ONLY (tables, mapper)
- possibly_impacted → UNKNOWN (InheritDirectoryDto) / MODIFY+assumption (InstanceDetailAtom)
- 具体 method/field symbol 不可证 → planner_visible:false (5 items)

### Coverage Preview

**New:** instance_inherit_workflow, ui_param_control_chain, chapter_tuple_inherit_6843
**Repeated:** VERIFY_ONLY data layer, UNKNOWN possibly_impacted DTO, NO_CHANGE template/taxonomy
**Still unvalidated:** ADD planner_visible, CONFIGURE, MIGRATE, multi-module cross-repo

---

## Frozen Asset Index

| Asset | Hash (file SHA256) |
|-------|-------------------|
| golden-implementation-plan.yaml | 00e82b7c… |
| assertions.yaml | df449ead… |
| eval-spec.yaml | 91092dfb… |
| cold-validation-gate.yaml | db0b46cd… |
| cold-validation-leakage-policy.yaml | 3c1c9e02… |
| cold-validation-runner-prompt.md | 2ff9ac32… |
| planning-temporal-cutoff.yaml | 2afe7327… |
| freeze-manifest.yaml | (self) |

---

## Lifecycle

| Stage | Status |
|-------|--------|
| STEP 06 | OPEN |
| STEP 06-L2 | READY |
| STEP 07 | NOT STARTED |
| Cold Runs | NOT EXECUTED |
| Intervention Modified | false |
| Business Code Modified | false |
