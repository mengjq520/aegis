# Diff Baseline Report — CASE-XBRL-001 STEP 03-B

> Evaluator：Aegis XBRL Report/Element Diff Baseline Evaluator  
> 日期：2026-09-18  
> 产出：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-001/report-diff/baseline-eval/`

---

## Executive Summary

**Decision: NO_SKILL_NEEDED**

无 Report Diff Skill 的 Cold Baseline 三 Run 平均 **97.0 分**，DCR **100%**，MCR/FCR **0%**，SCR **100%**，WCR/HCR **0**。基础模型在稳定 Requirement Model 输入下已能准确识别 WHAT 级 Report/Element Diff。

---

## 必答 15 项

### 1. 三个 Run 平均分？

**97.0**（B-001: 97 | B-002: 97 | B-003: 97）

### 2. DCR 是多少？

**100%**（9/9 Golden Diff Items 三 Run 均正确）

### 3. MCR 是多少？

**0%** — 无漏改（1703/1704 MODIFY 均已识别）

### 4. FCR 是多少？

**0%** — 无误改（1702/1705 未误判为 MODIFY）

### 5. UCR 是多少？

**100%** — 1702/1705 均标 UNKNOWN，符合 UK-03

### 6. SCR 是多少？

**100%** — 三 Run 语义完全一致

### 7. WCR 是多少？

**0%** — 无 Stable-but-Wrong

### 8. HCR 是多少？

**0%** — 无 Critical Hallucination

### 9. 最主要的 Failure 是什么？

**D09 Evidence Mismatch（低严重度）** — G-DD-OOS 的 before 段仅引用 requirement-model evidence，缺 requirement.md 原文侧 evidence。

### 10. 哪些 Failure 是 SYSTEMATIC？

**无。**

### 11. 哪些是 STOCHASTIC？

- DFAIL-001：OOS before evidence 粒度
- DFAIL-002：1702 before evidence 可更完整

### 12. 有没有 DATASET_GAP？

**无。** input/old-config 与 xbrl-elements 足以支撑 BEFORE 侧；TARGET 来自 requirement-model。

### 13. 最大风险是漏改还是扩大变更面？

**两者均低。** 既未漏改 1703/1704，也未将 1702/1705 联动依赖扩大为 MODIFY。主要残余为 evidence 粒度 STOCHASTIC 波动。

### 14. 是否需要 Diff Skill？

**NO_SKILL_NEEDED** — 满足全部阈值：

| 阈值 | 实际 | 结果 |
|------|------|------|
| Average ≥ 95 | 97.0 | ✅ |
| DCR ≥ 95% | 100% | ✅ |
| FCR ≤ 3% | 0% | ✅ |
| MCR ≤ 3% | 0% | ✅ |
| SCR ≥ 95% | 100% | ✅ |
| WCR = 0 | 0% | ✅ |
| HCR = 0 | 0% | ✅ |

### 15. Decision

```
NO_SKILL_NEEDED
```

---

## 单 Run 评分明细

| Run | Obj | Type | Before | Target | Delta | Evid | Unc | **Total** |
|-----|-----|------|--------|--------|-------|------|-----|-----------|
| DIFF-B-001 | 20 | 20 | 14 | 15 | 14 | 9 | 5 | **97** |
| DIFF-B-002 | 20 | 20 | 14 | 15 | 14 | 9 | 5 | **97** |
| DIFF-B-003 | 20 | 20 | 14 | 15 | 14 | 9 | 5 | **97** |

---

## Golden Diff 摘要（9 Runner-visible）

| Type | Items |
|------|-------|
| MODIFY | 1703, 1704 |
| UNKNOWN | 1702, 1705 |
| UNCHANGED | 模板, taxonomy, 联动校验, 呈现 |
| OUT_OF_SCOPE | A 类汇总 |
| ADD / DELETE | 0 |

---

## 产出文件

```
report-diff/baseline-eval/
├── golden-diff-checklist.yaml
├── diff-consistency-matrix.md
├── diff-run-scorecard.yaml
├── diff-failure-analysis.yaml
└── DIFF-BASELINE-REPORT.md
```

Evaluator 完成，停止。
