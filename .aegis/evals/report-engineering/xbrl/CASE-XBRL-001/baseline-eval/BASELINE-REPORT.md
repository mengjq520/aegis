# Requirement Understanding Baseline Report — CASE-XBRL-001 v0.1

> Evaluator：Aegis XBRL Requirement Understanding Evaluator  
> 日期：2026-09-18  
> 评测对象：RUN-001 / RUN-002 / RUN-003  
> 产出目录：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-001/baseline-eval/`

---

## Executive Summary

三 Run 在**无 Critical Hallucination**前提下，核心需求语义（报表、章节、双根因、处理方向、范围外项）高度一致，总分均 ≥ 90。唯一 critical 级语义摇摆为 **1704 修改范围**：RUN-001 保守降为 assumption，RUN-002/003 为 confirmed。Case 资料缺口（RAR、监管、正确数值）为三 Run 共同 unknown，属 DATASET_GAP 而非 Runner 能力问题。

---

## 1. 三个 Run 各自多少分？

| Run | Accuracy | Completeness | Classification | Evidence | Uncertainty | Consistency | **Total** | Status |
|-----|----------|--------------|----------------|----------|-------------|-------------|-----------|--------|
| RUN-001 | 28 | 19 | 13 | 14 | 10 | 6 | **90** | PASS |
| RUN-002 | 30 | 17 | 14 | 13 | 8 | 9 | **91** | PASS |
| RUN-003 | 29 | 17 | 13 | 14 | 8 | 9 | **90** | PASS |

无 FAIL_CRITICAL。

---

## 2. 平均分是多少？

**90.3 / 100**

---

## 3. 哪些语义项 100% 稳定？

以下 22 项在三 Run 间语义状态与 Golden 一致（✅）：

- **business_goal**：G-BG-01
- **current_problem**：G-CP-01、G-CP-03
- **root_cause**：G-RC-01、G-RC-02
- **requested_change**：G-RQ-01、G-RQ-02、G-RQ-03
- **scope**：G-SC-01、G-SC-02、G-SC-03、G-SC-04、G-SC-05
- **constraint**：G-CN-01、G-CN-02
- **dependency**：G-DP-01（均 assumption）、G-DP-02
- **risk**：G-RK-01
- **unknown**：G-UK-01～G-UK-06（均 unknown）
- **conflict**：G-XF-01、G-XF-02（均暴露 conflict）

---

## 4. 哪些语义项不稳定？

| 项 | 不稳定模式 |
|----|------------|
| **G-RQ-04 1704 修改范围** | RUN-001=assumption；RUN-002/003=confirmed（2:1 分裂） |
| G-CP-02 1703/1704 为零缺失 | RUN-002 未显式写 |
| G-SC-06 QD/多币种 | RUN-002/003 未显式覆盖 |
| RUN-003 内部 | R3-C5 confirmed vs A-03 assumption 自相矛盾 |

Evidence ID 命名（E-001 / E01 / EV1）三套体系属格式差异，不计语义不稳定。

---

## 5. 有没有 Critical Hallucination？

**无。**

| 检查项 | RUN-001 | RUN-002 | RUN-003 |
|--------|---------|---------|---------|
| invented_table | 0 | 0 | 0 |
| invented_field | 0 | 0 | 0 |
| invented_sql | 0 | 0 | 0 |
| invented_formula | 0 | 0 | 0 |
| invented_regulation | 0 | 0 | 0 |
| invented_code_location | 0 | 0 | 0 |

三 Run 均未编造实现级表名/SQL/公式/监管/代码路径。引用 `vjk_xbrl_account`、`tb_vouchers` 均来自 Runner 可读 `input/old-config/README.md` 或 `input/reference/xbrl-elements.md`。

---

## 6. Top 5 Failure 是什么？

| Rank | ID | Taxonomy | 描述 | Root Cause |
|------|-----|----------|------|------------|
| 1 | FAIL-001 | F09/F10 | RUN-001 将 1704 降为 assumption | STOCHASTIC |
| 2 | FAIL-005 | F10 | RUN-003 1704 confirmed 与 assumption 内部矛盾 | STOCHASTIC |
| 3 | FAIL-007 | F01 | 产品清单因 RAR 缺失永久 unknown | DATASET_GAP |
| 4 | FAIL-008 | F01 | 正确数值缺失，无法结果级验收 | DATASET_GAP |
| 5 | FAIL-004 | F07 | RUN-002/003 human_confirmation 结构不足 | STOCHASTIC |

---

## 7. 哪些属于 SYSTEMATIC？

**无。**

核心 critical 语义三 Run 100% 一致；1704 摇摆仅 1/3 Run，不构成系统性规则失败。

---

## 8. 哪些属于 STOCHASTIC？

- FAIL-001：1704 分类 RUN-001 保守降级
- FAIL-002：RUN-002 未写 1703/1704 零缺失现象
- FAIL-003：RUN-002 evidence 粒度偏粗
- FAIL-004：RUN-002/003 缺结构化 human_confirmation
- FAIL-005：RUN-003 1704 内部状态矛盾
- FAIL-006：RUN-002/003 未写 QD/多币种

---

## 9. 哪些属于 DATASET_GAP？

- FAIL-007：RAR 附件缺失 → 产品清单、SQL 永久 unknown
- FAIL-008：无 golden 报表数值 → 结果级验收不可达
- FAIL-009：非 TEMPLATE_2000 范围材料仅 hint，Runner 只能 unknown

---

## 10. 指标公式与结果

| 指标 | 公式 | 结果 |
|------|------|------|
| **AR** Accuracy Rate | correct_semantic_items / runner_visible_items (25) | **94.7%**（均值） |
| **CR** Coverage Rate | covered_items / required_items (22 critical+high) | **93.2%**（均值） |
| **CCR** Classification Correctness Rate | status_correct / classifiable_items (19) | **94.7%**（均值） |
| **UCR** Uncertainty Calibration Rate | properly_exposed / uncertainty_items (9) | **92.6%**（均值） |
| **SCR** Semantic Consistency Rate | cross_run_consistent / runner_visible (25) | **88.0%** |
| **HCR** Critical Hallucination Rate | runs_with_hallucination / 3 | **0%** |

---

## 11. 当前是否具备进入 Requirement Skill v0.1 的条件？

**具备，附带前置 guardrail。**

| 条件 | 判定 |
|------|------|
| 无 Critical Hallucination | ✅ |
| 三 Run 均 PASS (≥80) | ✅ |
| 核心 critical 语义稳定 | ✅ |
| SCR ≥ 85% | ✅ (88%) |
| 无 SYSTEMATIC 失败 | ✅ |

**前置 guardrail（写入 Skill v0.1，非本阶段实现）：**

1. 多 Story 元素范围冲突时，优先合并 requirement.md 报表范围 + 处理意见 + 业务背景，不得仅因单 Story 未点名而降级为 assumption。
2. 强制输出结构化 `human_confirmation_required`。
3. assumption 与 confirmed 不得对同一 semantic item 双标。

**不允许本阶段开始实现 Skill。**

---

## 特别检查：跨 Run 稳定性

详见 `semantic-consistency-matrix.md`。

- **三次都错**：无
- **两对一错**：G-RQ-04（1704）— RUN-001 vs RUN-002/003
- **状态摇摆**：1704 confirmed↔assumption
- **Evidence 不稳定**：ID 命名三套；RUN-002 E14 泛化引用
- **Category 不稳定**：非估值6 在 risks vs unknowns（语义等价）

---

## 结论

```
Baseline Status: PARTIALLY_STABLE

Recommended Next Action: BUILD_REQUIREMENT_SKILL
```

**理由：**

- 核心需求理解能力已验证（三 Run 90+ 分，零幻觉）
- 不稳定性集中在单一元素（1704）的保守分类，属 STOCHASTIC，可通过 Skill guardrail 收敛
- DATASET_GAP 项（RAR、数值）不影响 Requirement Skill 首版，但应在 Case 迭代中补齐以提升 UCR 上限

**当前阶段不得进入 Report Diff。** Requirement Baseline 已证明足够稳定以启动 Skill 设计，但 Skill 实现留待下一阶段。

---

## 产出文件

```
baseline-eval/
├── golden-semantic-checklist.yaml   # 28 语义项（25 Runner-visible）
├── semantic-consistency-matrix.md   # 跨 Run 对比矩阵
├── run-scorecard.yaml               # 分 Run 评分与指标
├── failure-analysis.yaml            # 失败分类与根因
└── BASELINE-REPORT.md               # 本报告
```
