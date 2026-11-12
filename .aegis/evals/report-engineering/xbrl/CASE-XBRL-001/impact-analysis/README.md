# CASE-XBRL-001 — Impact Analysis Contract & Eval Preparation

> **STEP 05-A** | 合约冻结 | **不运行** Impact Analysis Baseline

## 目的

在 IA-B-001~003 执行前，冻结：

- Capability Boundary（WHERE 影响，非 HOW 实现）
- Output Schema（`schema/impact-analysis.schema.yaml`）
- Golden Impact Checklist（`golden-impact-checklist.yaml`）
- Evaluator Spec（`eval-spec.yaml`）
- Leakage Policy + Temporal Cutoff（`leakage-policy.yaml`）
- Baseline Experiment Spec（`experiment-spec.yaml`）

## 上游 Capability（已发布）

| Capability | Version | Skill Required |
|------------|---------|----------------|
| Requirement Understanding | v1.0.0 | — |
| Report / Element Diff | v1.0.0 | **false** |
| Field Mapping | v1.0.0 | **false** (`model_plus_contract`) |

## Canonical Input（Runner 未来只读）

```
requirement-model.yaml  ← RUN-007
report-diff.yaml        ← DIFF-B-001
field-mapping.yaml      ← MAP-B-001
CASE input/** + baseline/**（temporal cutoff 前代码库）
```

Runner **不得**重新决定 Requirement / Diff / Field Mapping 结论。

## Impact Analysis 回答什么

**WHERE IS THE SYSTEM IMPACT?**

```
UPSTREAM CHANGE → DATA/SEMANTIC MAPPING → DEPENDENCY PATH → TECHNICAL ARTIFACT → IMPACT CLASSIFICATION
```

## 禁止回答

- Java Patch / SQL 改写 / XML 逐行修改
- DDL / 配置赋值 / 测试代码实现
- Implementation 方案

## 产出文件

| 文件 | 用途 |
|------|------|
| `schema/impact-analysis.schema.yaml` | Runner 产出 `impact-analysis.yaml` 的 Canonical Schema |
| `golden-impact-checklist.yaml` | Evaluator Golden（含 runner_visible 区分） |
| `eval-spec.yaml` | 指标公式、权重、Failure Taxonomy、Skill Gate |
| `assertions.yaml` | Runner 可见断言清单（无答案） |
| `leakage-policy.yaml` | Runner 禁读 + Temporal Cutoff |
| `experiment-spec.yaml` | Baseline 实验 Manifest |

## Golden 摘要（v1.0）

| 维度 | 数量 |
|------|------|
| Total Items | 21 |
| Runner-visible | 16 |
| Evaluator-only | 5 |
| Critical | 7 |
| Unknown Golden | 3 |
| Verification-only | 1 |
| Out-of-Scope | 1 |
| Not Impacted | 4 |
| Required Runner-visible Impacts | 9 |

## 指标（冻结）

| 指标 | 公式 |
|------|------|
| **IAR** | correct_impact_items / runner_visible_impact_items (16) |
| **ICR** | correctly_found_required / required_runner_visible (9) |
| **FIR** | false_impacted_claims / all_impacted_claims |
| **DPR** | correct_dependency_paths / evaluable_paths (12) |
| **ETR** | properly_grounded / all_confirmed_impact_claims |
| **UCR** | properly_calibrated_unknowns / golden_unknown (3) |
| **SCR** | cross_run_consistent / runner_visible (16) |
| **WCR** | stable_but_wrong / runner_visible (16) |
| **HCR** | runs_with_critical_hallucination / total_runs |
| **SBR** | runs_with_stage_boundary_violation / total_runs |

## 评分权重（冻结，合计 100）

Target/Upstream Traceability 10 | Artifact Identification 25 | Impact Coverage 20 | Impact Classification 10 | Dependency Reasoning 15 | Evidence 10 | Uncertainty 5 | Stage Boundary 5

## Skill Necessity Gate（冻结）

- **NO_SKILL_NEEDED**: Avg≥95, IAR/ICR/DPR/ETR/UCR/SCR≥95%, FIR≤3%, WCR/HCR/SBR=0
- **SKILL_RECOMMENDED**: Avg 90~95, 无 Critical
- **SKILL_REQUIRED**: Avg<90 或系统性 I01/I02/I05/I06 或 Invented Artifact/Symbol 或 WCR>0

## Temporal Cutoff

- Git: `fc36db9aaae37c03b3644c2310461c2bbc31d4cf`（before_commit）
- Runner 不得读取 `5dbab97f70` 及之后变更

## 下一步（本阶段不做）

- ❌ IA-B-001 / IA-B-002 / IA-B-003
- ❌ Impact Analysis Skill 创建
- ❌ Implementation / Validation

## Baseline Experiment 前置条件

全部 13 项冻结检查通过 → **满足 Baseline Experiment 条件**。
