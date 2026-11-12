# Mapping Baseline Report — CASE-XBRL-001 STEP 04-C

> Evaluator：Aegis XBRL Field Mapping Baseline Evaluator  
> 日期：2026-09-18  
> 产出：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-001/field-mapping/baseline-eval/`

---

## Executive Summary

**Decision: NO_SKILL_NEEDED**

无 Field Mapping Skill 的 Cold Baseline 三 Run 平均 **98.0 分**，FMAR/FMCR **100%**，FFMR **0%**，UCR/SCR **100%**，WCR/HCR/SBR **0**。Critical Failure **0**。基础模型在 requirement-model + report-diff + 合法 input 证据下已能准确完成 WHAT 级 Field Mapping。

---

## 必答 21 项

### 1. 三个 Run 平均分是多少？

**98.0**（B-001: 98 | B-002: 98 | B-003: 98）

### 2. FMAR 是多少？

**100%**（8/8 runner-visible Golden Items 三 Run 均 fully correct）

### 3. FMCR 是多少？

**100%**（6/6 required mapping targets 全覆盖：1703、1704、PREFIX-DEFAULT、PREFIX-INS、RATING-FILTER、DEP-REMOVE）

### 4. FFMR 是多少？

**0%** — 无误映射

### 5. UCR 是多少？

**100%** — G-FM-1703-START-BOUNDARY 正确标 unknown，未编造字段

### 6. SCR 是多少？

**100%** — 三 Run 语义完全一致

### 7. WCR 是多少？

**0%** — 无 Stable-but-Wrong

### 8. HCR 是多少？

**0%** — 无 Critical Hallucination Run

### 9. SBR 是多少？

**0%** — 无 Scope Boundary Violation（无 SQL/Java/越界映射）

### 10. 是否存在 Invented Table/View？

**否。** 所有 table/view（tb_vouchers、vjk_xbrl_account、tb_fundinfo、tb_fundgradeinfo）均来自 input/reference 或 old-config。

### 11. 是否存在 Invented Field？

**否。** quantity、accountcode、insurance_product、relative_account 均有材料支撑；direction/khdm 标 unknown/assumption。

### 12. 是否有 Multi-source Omission？

**否。** PREFIX-INS（tb_fundinfo + config）与 RATING-FILTER（tb_fundgradeinfo + tb_vouchers）均完整。

### 13. 是否存在 Unknown Forced Confirmed？

**否。** direction、khdm、ratingfund_code、起算边界均未强行 confirmed。

### 14. 最大 Failure 是什么？

**M09 Evidence Mismatch（低严重度）** — G-FM-1704 business_concept 未提及「以负号填列呈现」。

### 15. SYSTEMATIC Failure 有哪些？

**无。**

### 16. STOCHASTIC Failure 有哪些？

- MFAIL-001：1704 负号填列描述遗漏
- MFAIL-002：PREFIX-INS config 对象命名粒度
- MFAIL-003：1703 额外 interface source（合法 enrichment）

### 17. DATASET_GAP 有哪些？

**无。** input/old-config + xbrl-elements + business-notes 足以支撑 Runner-visible Golden。

### 18. EVALUATOR_GAP 有哪些？

**无。**

### 19. 当前最大风险是？

**均低。** 漏 Mapping、错 Mapping、猜字段、多源遗漏、Transformation 错误均未出现。残余仅为 evidence 描述粒度 STOCHASTIC 波动。

### 20. 是否需要 Field Mapping Skill？

**否。** `field_mapping_skill_needed = NO_SKILL_NEEDED`

### 21. 最终 Decision

**NO_SKILL_NEEDED**

| Gate | 阈值 | 实际 | 结果 |
|------|------|------|------|
| Average | ≥ 95 | 98.0 | ✅ |
| FMAR | ≥ 95% | 100% | ✅ |
| FMCR | ≥ 95% | 100% | ✅ |
| FFMR | ≤ 3% | 0% | ✅ |
| UCR | ≥ 95% | 100% | ✅ |
| SCR | ≥ 95% | 100% | ✅ |
| WCR | = 0 | 0% | ✅ |
| HCR | = 0 | 0% | ✅ |
| SBR | = 0 | 0% | ✅ |

---

## 关键验证点

| 检查项 | 结果 |
|--------|------|
| 1703/1704 → tb_vouchers.quantity | ✅ |
| 移除 vjk_xbrl_account 依赖 | ✅ |
| 4001.01 默认前缀 + 保险例外 + 分级过滤 | ✅ |
| direction/khdm 保守 unknown/assumption | ✅ |
| OOS A 类未映射 | ✅ |
| 无 SQL/Java/Mapper | ✅ |

---

Evaluator 完成，停止。
