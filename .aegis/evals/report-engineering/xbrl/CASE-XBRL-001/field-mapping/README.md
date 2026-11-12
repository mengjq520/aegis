# CASE-XBRL-001 — Field Mapping Contract & Eval Preparation

> **STEP 04-A** | 合约冻结 | **不运行** Field Mapping Baseline

## 目的

在 MAP-B-001~003 执行前，冻结：

- Capability Boundary（WHAT 映射，非 HOW 实现）
- Output Schema（`field-mapping.schema.yaml`）
- Golden Semantic Mapping（`golden-mapping-checklist.yaml`）
- Evaluator Spec（`eval-spec.yaml`）
- Leakage Policy（`leakage-policy.yaml`）

## 上游 Capability（已发布）

| Capability | Version | Skill Required |
|------------|---------|----------------|
| Requirement Understanding | v1.0.0 | — |
| Report / Element Diff | v1.0.0 | **false** (`model_plus_contract`) |

## Canonical Input（Runner 未来只读）

```
requirement-model.yaml  ← RUN-007
report-diff.yaml        ← DIFF-B-001
CASE input/** + baseline/**（当前系统 Mapping 证据）
```

Runner **不得**重新决定 Requirement Scope 或 Report Diff Scope。

## Field Mapping 回答什么

一个 Report / XBRL Element 映射到：

1. **Business Concept**
2. **Source Object**
3. **Source Field**
4. **Transformation Semantics**

## 禁止回答

- SQL 设计 / 生成
- Java / Mapper / Service / Controller
- 代码 Patch
- Impact Analysis

## 产出文件

| 文件 | 用途 |
|------|------|
| `field-mapping.schema.yaml` | Runner 产出 `field-mapping.yaml` 的 Canonical Schema |
| `golden-mapping-checklist.yaml` | Evaluator Golden（含 runner_visible 区分） |
| `eval-spec.yaml` | 指标公式、权重、Failure Taxonomy、Skill Gate |
| `assertions.yaml` | Runner 可见断言清单（无答案） |
| `leakage-policy.yaml` | Runner 禁读策略 |

## Golden 摘要（v1.0）

| 维度 | 数量 |
|------|------|
| Total Items | 12 |
| Runner-visible | 8 |
| Evaluator-only | 4 |
| Critical | 6 |
| Unknown Golden | 1 |
| Out-of-Scope | 1 |

## 指标（冻结）

| 指标 | 公式 |
|------|------|
| **FMAR** | fully_correct / runner_visible_items |
| **FMCR** | covered_required_targets / required_mapping_targets (6) |
| **FFMR** | false_mapping_items / runner_visible_items |
| **UCR** | properly_calibrated_unknowns / unknown_golden_items (1) |
| **SCR** | cross_run_consistent / runner_visible_items |
| **WCR** | stable_but_wrong / runner_visible_items |
| **HCR** | runs_with_critical_hallucination / total_runs |
| **SBR** | scope_boundary_violations / runner_visible_items |

## 评分权重（冻结，合计 100）

Target Coverage 15 | Business Concept 15 | Source Object 20 | Source Field 20 | Transformation 15 | Evidence 10 | Uncertainty 5

## Skill Necessity Gate（冻结）

- **NO_SKILL_NEEDED**: Avg≥95, FMAR/FMCR≥95%, FFMR≤3%, UCR/SCR≥95%, WCR/HCR/SBR=0
- **SKILL_RECOMMENDED**: Avg 90~95, 无 Critical
- **SKILL_REQUIRED**: Avg<90 或系统性错误 / Invented Table/Field / WCR>0

## 下一步（本阶段不做）

- ❌ MAP-B-001 / MAP-B-002 / MAP-B-003
- ❌ Field Mapping Skill 创建
- ❌ Impact Analysis (STEP 05)

## Baseline Experiment 前置条件

全部 9 项冻结检查通过 → **满足 Baseline Experiment 条件**。
