# CASE-XBRL-001 — Implementation Planning Contract & Eval Preparation

> **STEP 06-A** | 合约冻结 | **不运行** Implementation Planning Baseline

## 目的

在 IP-B-001~003 执行前，冻结：

- Capability Boundary（WHAT TO CHANGE，非 THE FINAL CODE）
- Output Schema（`schema/implementation-plan.schema.yaml`）
- Golden Implementation Plan（`golden-implementation-plan.yaml`）
- Evaluator Spec（`eval-spec.yaml`）
- Leakage Policy + Planning Temporal Cutoff
- Baseline Experiment Spec（`experiment-spec.yaml`）
- Skill Necessity Gate（`skill-necessity-gate.yaml`）

## 上游 Pipeline（已 ACCEPTED / CLOSED）

| Stage | Artifact | Run ID | Hash (prefix) |
|-------|----------|--------|---------------|
| Requirement | requirement-model.yaml | RUN-007 | ef2f6504… |
| Report Diff | report-diff.yaml | DIFF-B-001 | ae1bbff8… |
| Field Mapping | field-mapping.yaml | MAP-B-001 | 75b21141… |
| Impact Analysis | impact-analysis.yaml | IA-B-001 | baseline 99 / NO_SKILL_NEEDED |

## Implementation Planning 回答什么

**WHAT TO CHANGE + IN WHAT ORDER + HOW TO VERIFY**

```
Requirement → Diff → Mapping → Impact → Change Unit → Action → Intent → Order → Verification
```

## 禁止回答

- Java Patch / SQL 改写 / XML 逐行修改
- DDL / 配置最终值 / 测试代码实现
- Actual Implementation

## 产出文件

| 文件 | 用途 |
|------|------|
| `schema/implementation-plan.schema.yaml` | Runner 产出 `implementation-plan.yaml` 的 Canonical Schema |
| `golden-implementation-plan.yaml` | Evaluator Golden（含 planner_visible 区分） |
| `eval-spec.yaml` | 指标公式、权重、Failure Taxonomy P01-P18、Skill Gate |
| `assertions.yaml` | Runner 可见断言清单（无答案） |
| `leakage-policy.yaml` | Runner 禁读 + Planning Temporal Cutoff |
| `planning-temporal-cutoff.yaml` | Impact 完成后、Implementation 开始前 cutoff |
| `skill-necessity-gate.yaml` | NO_SKILL_NEEDED / SKILL_RECOMMENDED / SKILL_REQUIRED |
| `experiment-spec.yaml` | Baseline 实验 Manifest |
| `implementation-planning-runner-prompt.md` | Runner 能力边界 |
| `freeze-manifest.yaml` | 冻结 Hash 完整性 |

## Golden 摘要（v1.0）

| 维度 | 数量 |
|------|------|
| Total Change Units | 21 |
| planner_visible | 16 |
| planner_visible:false | 5 |
| MODIFY | 3 |
| ADD | 5（全部 evaluator-only） |
| VERIFY_ONLY | 3 |
| NO_CHANGE | 4 |
| UNKNOWN | 5 |
| OUT_OF_SCOPE | 1 |
| Ordering Relations | 9 |
| Verification Items | 13 |
| Rollback/Risk Items | 8 |
| Critical Golden Items | 7 |
| Human Confirmation | 3 |

## 推荐实施顺序（Golden）

1. **CORE_CHANGE** — CU-001 Mapper → CU-002/003 Funclib（可并行）
2. **INTEGRATION** — CU-004 Service/Atom 链验证
3. **VALIDATION** — CU-005 tb_vouchers 对账、CU-009 联动回归、CU-006 vjk NO_CHANGE 回归

## 指标（冻结）

| 指标 | 公式 |
|------|------|
| **IPAR** | correct_plan_items / planner_visible_golden_plan_items (16) |
| **IPCR** | correctly_covered / required_planner_visible (12) |
| **FAR** | false_change_actions / all_asserted_change_actions |
| **OAR** | correct_ordering_relations / evaluable_ordering_relations (9) |
| **VCR** | correct_verification_plans / required_verification_items (13) |
| **RCR** | correct_rollback_or_risk / required_rollback_or_risk_items (8) |
| **ETR** | properly_grounded / all_confirmed_plan_claims |
| **UCR** | properly_calibrated_unknowns / golden_unknown_plan_items (5) |
| **SCR/WCR/HCR/SBR** | 同 Impact Analysis 定义 |

## Skill 策略

- **本阶段不创建** `xbrl-implementation-planning` Skill
- Baseline 目的：判断 Model + Contract 是否已足够

## 下一步

```
STEP_06A_STATUS: FROZEN
NEXT: RUN_IMPLEMENTATION_PLANNING_COLD_BASELINE
```
