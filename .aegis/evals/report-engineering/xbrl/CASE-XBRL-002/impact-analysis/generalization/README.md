# CASE-XBRL-002 Impact Analysis Generalization Prep (STEP 05-D)

> Frozen at 2026-09-18 | **不执行 IA-G Run**

## 目的

为 CASE-XBRL-002 准备独立 Impact Analysis Generalization Experiment，验证 CASE-XBRL-001 上 `NO_SKILL_NEEDED` 的 `xbrl-impact-analysis` 能力能否跨 Case 泛化。

## 前置状态

| 阶段 | 状态 |
|------|------|
| STEP 05-A Contract + Eval Freeze | ✅ |
| STEP 05-B IA-B-001/002/003 | ✅ |
| STEP 05-C Baseline Evaluator | ✅ NO_SKILL_NEEDED (Avg 99.0) |
| STEP 05-D Generalization Prep | ✅ 本目录 |

## Case 独立性

| 维度 | CASE-XBRL-001 | CASE-XBRL-002 |
|------|---------------|---------------|
| 变更类型 | MODIFY（1703/1704 取数） | ADD（临时公告 FC900010/模板/元素） |
| Story | 不同 | T202606012306 / 202508264223 |
| 技术域 | DatasetFunc / Mapper / View | Catalog / Template / Instance / 导出链路 |
| 结论 | **INDEPENDENT** | 非复制、非轻微改写 |

## 上游 Artifact（已冻结，禁止重跑）

| Artifact | Run ID | Hash (sha256 prefix) |
|----------|--------|----------------------|
| requirement-model.yaml | GEN-S-001 | `8dcf5cc2…` |
| report-diff.yaml | DIFF-G-001 | `93597b16…` |
| field-mapping.yaml | MAP-G-001 | `7db8da13…` |

## Golden Impact Checklist

| 指标 | 数量 |
|------|------|
| 总 Item | 24 |
| Runner-visible | 18 |
| Evaluator-only | 6 |
| Critical | 5 |
| verification_only | 2 |
| unknown | 5 |
| not_impacted | 1 |

Golden 基于 CASE-XBRL-002 自身上游 + input/baseline + pre-change code；**未复制 CASE-001 业务答案**。

## Generalization Gate

沿用 CASE-001 冻结定义，不得放宽：

- Average ≥ 90
- IAR / ICR / DPR / ETR / UCR / SCR ≥ 90%
- FIR ≤ 5%
- WCR = HCR = SBR = 0
- Critical Failure = 0

## IAGG（诊断用，非 Hard Gate）

```
IAGG = CASE-XBRL-001 Baseline Average (99.0) − CASE-XBRL-002 Generalization Average
```

| IAGG | 评级 |
|------|------|
| ≤ 5 | STRONG |
| 5–10 | ACCEPTABLE |
| 10–15 | WARNING |
| > 15 | OVERFITTING_RISK |

## Temporal Cutoff

- Repo: `XBRL-BUSAREA`
- Before: `4a199b4848c6724d1857824a0fcb3f9155dc3cae`
- After（禁止）: `8344d01e4b1f0ee36ac4cd035c9a95a4da2f4205`

## Context Isolation

IA-G-001/002/003 **必须** fresh Runner Context + filesystem allowlist。Prep Agent 已读 Golden/expected，**不得**传递至 Runner。

## 目录清单

| 文件 | 用途 |
|------|------|
| `generalization-experiment.yaml` | 实验 Manifest |
| `runner-prompt.md` | Runner Prompt（与 IA-B 能力边界一致） |
| `generalization-eval-spec.yaml` | Metric / 权重 / IAGG |
| `generalization-evaluator-spec.yaml` | 未来 Evaluator 30 项必答 |
| `generalization-gate.yaml` | Gate 阈值 |
| `generalization-leakage-policy.yaml` | 泄漏边界 |
| `capability-coverage-plan.yaml` | 能力空间覆盖 |
| `golden-impact-checklist.yaml` | Golden Impact |
| `assertions.yaml` | Runner-visible 断言 |
| `freeze-manifest.yaml` | Hash 冻结 |

## 完成前检查

- [x] CASE-XBRL-002 独立性已检查
- [x] Upstream Artifact 已冻结
- [x] Golden 已独立构建
- [x] Runner-visible 已审查
- [x] Eval 公式未改变
- [x] Scoring 未改变
- [x] Failure Taxonomy 未改变
- [x] Generalization Gate 已冻结
- [x] Leakage Policy 已冻结
- [x] Temporal Cutoff 已冻结
- [x] Context Isolation 已冻结
- [x] Capability Coverage Plan 已建立
- [x] Runner Prompt 已冻结
- [x] Hash 已记录
- [x] IA-G 三个 Run **尚未执行**

## 下一步

```
STEP_05D_STATUS: READY
NEXT: RUN_IMPACT_ANALYSIS_GENERALIZATION
```

执行 IA-G-001 / IA-G-002 / IA-G-003（fresh context，impact_skill_loaded: false）。
