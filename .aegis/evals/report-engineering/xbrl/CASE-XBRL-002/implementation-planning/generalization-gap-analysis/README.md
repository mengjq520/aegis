# CASE-XBRL-002 — Implementation Planning Generalization Gap Analysis (STEP 06-G)

**Stage:** `implementation-planning-generalization-gap-analysis`  
**Case:** CASE-XBRL-002  
**Source Decision:** `GENERALIZATION_PARTIAL` (STEP 06-F)  
**Analyzed:** 2026-09-20

## Purpose

诊断 CASE-XBRL-002 为何仅得到 `GENERALIZATION_PARTIAL`，将所有 Failure 拆分为六类 Root Cause，并回答是否需要 Planning Capability Intervention。

**本阶段仅诊断** — 禁止创建 Skill、修改 Contract/Schema/Gate/Metrics、修改 IP-G Run 或重跑实验。

## Primary Outcome

| Field | Value |
|-------|-------|
| `experiment_valid` | true |
| `primary_decision` | **CAPABILITY_FIX_REQUIRED** |
| `next_action` | **BUILD_IMPLEMENTATION_PLANNING_INTERVENTION_V01** |
| `planning_skill_required_now` | **false** |
| `planning_intervention_required` | **true** |

## Artifacts

| File | Description |
|------|-------------|
| `planning-gap-failure-inventory.yaml` | 9 项 Failure 完整清单（P03×6, P12×1, Gate 症状, Meta） |
| `planning-upstream-error-trace.yaml` | 上游归因追踪（0 upstream error） |
| `planning-capability-gap-clusters.yaml` | Gap Cluster（GC-01, GC-04, GC-DATASET-01, GC-COV-01） |
| `planning-generalization-root-cause-matrix.md` | 逐项 6 问 Root Cause 矩阵 |
| `planning-intervention-candidates.yaml` | Intervention 候选 spec（IC-01, IC-02 推荐） |
| `planning-gap-coverage-analysis.yaml` | Coverage / IPGG / New Coverage 分析 |
| `planning-gap-decision.yaml` | 最终 Primary Decision |
| `IMPLEMENTATION-PLANNING-GAP-ANALYSIS-REPORT.md` | 53 问完整诊断报告 |

## Key Finding (One Line)

唯一 Gate 失败项 **SCR 66.7%** — 根因是 `possibly_impacted` 服务层 Action Calibration 跨 Run 不一致（非 Stable-but-Wrong）；IP-G-002=100 证明能力可达，需最小通用 Guardrail，**尚不能结论需要 Skill**。

## Inputs (Read-Only)

- STEP 06-A Contract / Schema / Golden / Eval Freeze
- CASE-XBRL-001 Baseline (`NO_SKILL_NEEDED`, avg 99.0)
- CASE-XBRL-002 IP-G-001/002/003 + STEP 06-F Evaluator 全套资产

## Constraints

- 未修改 IP-G-001/002/003
- 未创建 `xbrl-implementation-planning` Skill
- CASE-XBRL-002 当前仍为 `planning_generalization_case`；若 Intervention v0.1 使用本 Case 设计，将转为 `planning_development_case`
