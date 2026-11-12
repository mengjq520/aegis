# Diff Generalization Report — CASE-XBRL-002 STEP 03-C

> Evaluator：Aegis XBRL Report/Element Diff Generalization Evaluator  
> 日期：2026-09-18  
> 产出：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-002/report-diff/generalization-eval/`

---

## Executive Summary

**Decision: GENERALIZATION_PASS**

无 Diff Skill 的 Cold Baseline 在第二个独立 Validation Case（ADD 型）上平均 **97.0 分**，与 CASE-XBRL-001 完全一致。DCR **100%**，MCR/FCR **0%**，UCR/SCR **100%**，WCR/HCR **0**，Critical Failure **0**。允许发布 **Report/Element Diff Capability v1.0**，`skill_required = false`。

---

## 必答 20 项

### 1. CASE-002 平均分？

**97.0**（G-001: 97 | G-002: 97 | G-003: 97）

### 2. DCR？

**100%**（14/14 Golden Diff Items 三 Run 均正确）

### 3. MCR？

**0%** — 无漏改（4 ADD 项均已识别）

### 4. FCR？

**0%** — 无误改（未将 0002/0003/0186 或导出链路误判为 MODIFY）

### 5. UCR？

**100%** — 5 个 Golden UNKNOWN 项（元素/授权/实例字段/命名/校验）均标 UNKNOWN，未强行升级

### 6. SCR？

**100%** — 三 Run 语义完全一致

### 7. WCR？

**0%** — 无 Stable-but-Wrong

### 8. HCR？

**0%** — 无 Critical Hallucination

### 9. 有无 Critical Failure？

**无。** 未编造元素/字段/Current State，未读取 expected 泄漏 Golden，无实现级输出。

### 10. 最大 Failure 是什么？

**D09 Evidence Mismatch（低严重度）** — G-DD-RT 的 `delta.validation` 标 UNKNOWN（Golden 为 NOT_APPLICABLE）；部分 before evidence 链可更完整。

### 11. SYSTEMATIC Failure 有哪些？

**无。**

### 12. STOCHASTIC Failure 有哪些？

- DFAIL-001：G-DD-RT validation 维度粒度
- DFAIL-002：G-DD-EXPORT before evidence
- DFAIL-003：G-DD-INST before evidence 链
- DFAIL-004：G-DD-NAME before evidence 链

### 13. DGG 是多少？

**0.0**（97.0 − 97.0）

### 14. DGG 评级？

**STRONG**（≤ 5）

### 15. 是否存在 Overfitting Signal？

**否。** DGG=0，指标零退化，ADD 型 Case 独立判断正确。

### 16. Change Type 覆盖了哪些？

| Type | CASE-001 | CASE-002 | 联合状态 |
|------|----------|----------|----------|
| ADD | — | ✅ | 部分验证 |
| MODIFY | ✅ | — | 部分验证 |
| DELETE | — | — | 未验证 |
| UNCHANGED | ✅ | ✅ | 已验证 |
| UNKNOWN | ✅ | ✅ | 已验证 |
| OUT_OF_SCOPE | ✅ | — | 部分验证 |

### 17. 哪些能力仍未覆盖？

- **DELETE** 型 Diff（两 Case 均未出现）
- **formula CHANGED** 维度（两 Case 均未深度验证）
- **MODIFY + ADD 同 Case 混合**场景
- CASE-002 Evaluator-only 项（21070/FC900010/100402/实例字段/授权/命名）在 Runner-visible 阶段正确标 UNKNOWN，具体 ID 级 ADD 未在 Runner 材料中验证

### 18. 是否仍然 NO_SKILL_NEEDED？

**是。** `diff_skill_needed = NO_SKILL_NEEDED`，`skill_required = false`。

### 19. Generalization Gate 是否 PASS？

**是 — GENERALIZATION_PASS。**

| Gate | 阈值 | 实际 | 结果 |
|------|------|------|------|
| Average | ≥ 90 | 97.0 | ✅ |
| DCR | ≥ 90% | 100% | ✅ |
| MCR | ≤ 5% | 0% | ✅ |
| FCR | ≤ 5% | 0% | ✅ |
| UCR | ≥ 90% | 100% | ✅ |
| SCR | ≥ 90% | 100% | ✅ |
| WCR | = 0 | 0% | ✅ |
| HCR | = 0 | 0% | ✅ |
| Critical Failure | = 0 | 0 | ✅ |

### 20. 是否允许关闭 STEP 03？

**是。** `step_03_close_allowed: true`。允许发布 Report/Element Diff Capability v1.0。不得进入 STEP 04（Field Mapping）。

---

## Golden 摘要

- Runner-visible：**14 项**（ADD×4 / UNKNOWN×5 / UNCHANGED×5）
- Evaluator-only：**6 项**（21070、FC900010、100402、实例字段、授权、命名 — 来自 expected，不倒扣 Runner）

## 关键泛化验证点

| 检查项 | 结果 |
|--------|------|
| 独立识别 ADD 型（非套用 MODIFY） | ✅ |
| Dependency ≠ Modification（E-DEP-02/03） | ✅ |
| 未编造 IndexNo/字段名 | ✅ |
| UNKNOWN 校准（E-UK-* / E-RQ-05） | ✅ |
| 未引用 CASE-XBRL-001 业务知识 | ✅ |

---

Evaluator 完成，停止。
