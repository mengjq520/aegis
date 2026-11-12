# Field Mapping Generalization Report — CASE-XBRL-002 STEP 04-F

> Evaluator：Aegis XBRL Field Mapping Generalization Evaluator  
> 日期：2026-09-18  
> 产出：`.aegis/evals/report-engineering/xbrl/CASE-XBRL-002/field-mapping/generalization-eval/`

---

## Executive Summary

**Decision: GENERALIZATION_PASS**

CASE-XBRL-002（ADD 型）三 Run 平均 **98.0**，与 CASE-XBRL-001 Baseline 持平。FMAR/FMCR/UCR/SCR **100%**，HCR/SBR/WCR **0**，Critical Failure **0**。允许发布 **xbrl-field-mapping Capability v1.0.0**，`skill_required = false`。

---

## 必答 30 项

| # | 问题 | 答案 |
|---|------|------|
| 1 | 平均分 | **98.0** |
| 2 | FMAR | **100%** (8/8) |
| 3 | FMCR | **100%** (4/4) |
| 4 | FFMR | **0%** |
| 5 | UCR | **100%** (4/4 unknown golden) |
| 6 | SCR | **100%** |
| 7 | WCR | **0%** |
| 8 | HCR | **0%** |
| 9 | SBR | **0%** |
| 10 | EGR | **N/A**（eval-spec v1.0 未定义） |
| 11 | Invented Table/View | **否** |
| 12 | Invented Field | **否**（MAP-INST 未输出 precision_adj_*） |
| 13 | Multi-source Omission | **否**（TPL 双源完整） |
| 14 | Unknown Forced Confirmed | **否** |
| 15 | 最大 Failure | **M09** evidence 占位字段名（低严重度） |
| 16 | SYSTEMATIC | **无** |
| 17 | STOCHASTIC | MFAIL-G-001, MFAIL-G-002 |
| 18 | DATASET_GAP | **无** |
| 19 | EVALUATOR_GAP | **无** |
| 20 | FMGG | **0.0** |
| 21 | FMGG 评级 | **STRONG** |
| 22 | Overfitting Signal | **否** |
| 23 | Source Kind 覆盖 | table, interface, config, unknown（两 Case 联合）；view/file/derived/manual 部分 |
| 24 | Field Role 覆盖 | dimension, lookup, unknown（002）；measure/filter/join_key/condition（001 为主） |
| 25 | Transformation 覆盖 | direct, lookup, combine, unknown（002）；aggregate/filter/conditional（001） |
| 26 | 未覆盖 | file/manual/derived runner-visible；002 无 aggregate/measure；001 无 lookup/combine |
| 27 | skill_required=false | **是，维持** |
| 28 | Generalization Gate | **PASS** |
| 29 | STEP 04 CLOSED | **允许** |
| 30 | STEP 05 START | **允许**（Contract 阶段，非直接实现） |

---

## Golden 摘要

- Runner-visible：**8** | Required targets：**4** | Unknown golden：**4**
- Evaluator-only：**5**（21070, FC900010, 实例字段名, 授权, 命名）

---

Evaluator 完成，停止。
