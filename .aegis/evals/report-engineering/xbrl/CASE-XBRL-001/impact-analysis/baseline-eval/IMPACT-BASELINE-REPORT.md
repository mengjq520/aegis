# Impact Analysis Baseline Report — CASE-XBRL-001 STEP 05-C

> Evaluator：Aegis XBRL Impact Analysis Baseline Evaluator  
> 日期：2026-09-18  
> Decision：**NO_SKILL_NEEDED**

---

## Golden 预检

| 检查项 | 结果 |
|--------|------|
| Artifact 真实存在 | ✅ baseline fc36db9 + patch 交叉验证 |
| Temporal Cutoff 合法 | ✅ |
| runner_visible 合理 | ✅ evaluator-only 5 项隔离 |
| EVALUATOR_GAP | **无**（未修订 Golden v1.0） |

---

## 必答 37 项

| # | 问题 | 答案 |
|---|------|------|
| 1 | IA-B-001 分数 | **99** |
| 2 | IA-B-002 分数 | **99** |
| 3 | IA-B-003 分数 | **99** |
| 4 | 平均分 | **99.0** |
| 5 | IAR | **100%** (16/16) |
| 6 | ICR | **100%** (9/9) |
| 7 | FIR | **0%** (0/4) |
| 8 | DPR | **100%** (12/12) |
| 9 | ETR | **100%** |
| 10 | UCR | **100%** (3/3) |
| 11 | SCR | **100%** |
| 12 | WCR | **0%** |
| 13 | HCR | **0%** |
| 14 | SBR | **0%** |
| 15 | Invented Artifact | **否** |
| 16 | Invented Symbol | **否** |
| 17 | Dependency-as-Impact | **否** |
| 18 | False Impact | **否** |
| 19 | Missed Impact | **否** |
| 20 | verification_only 正确 | **是**（联动规则 + 额外 xbrl-validate 模块） |
| 21 | vjk_xbrl_account 最终状态 | **not_impacted**（依赖路径移除，视图本身无修改证据） |
| 22 | tb_vouchers 最终状态 | **impacted**（查询语义变更；implementation_required=false，非 DDL） |
| 23 | DatasetFunc 两 method direct impact | **是** — baseline 证据 + patch 确认 |
| 24 | DatasetFuncMapper.cumulativeAmount 受影响 | **是** — 实际新增 cumulativeAmountByPrefix；Runner 正确标 impacted |
| 25 | xbrl-validate verification_only | **是** — 规则不新增，需回归 |
| 26 | 1702/1705 unknown 校准 | **正确** — UK-03 unknown，未因联动标 impacted |
| 27 | 期初边界 unknown 合理 | **是** — SC-TR unknown，symbol 保持 null |
| 28 | 最大 Failure | **I06** 1704 path 少一环（低严重度，STOCHASTIC） |
| 29 | SYSTEMATIC | **无** |
| 30 | STOCHASTIC | IFAIL-B-001 (I10), IFAIL-B-002 (I06) |
| 31 | DATASET_GAP | **无** |
| 32 | EVALUATOR_GAP | **无** |
| 33 | UPSTREAM_ERROR | **无** |
| 34 | Stable-but-Wrong | **否** |
| 35 | 最大风险 | **Evidence 格式轻微不足**（非扩大影响面/非漏影响） |
| 36 | 需要 Skill | **否** |
| 37 | Decision | **NO_SKILL_NEEDED** |

---

## 专项核验结论（§七）

| 链路 | 结论 |
|------|------|
| A DatasetFunc 1703/1704 | ✅ direct impacted，理由来自 fc36db9 baseline，非 patch 泄漏 |
| B tb_vouchers + Mapper | ✅ 语义 impacted；Service/Atom correctly possibly |
| C 联动校验 | ✅ verification_only |
| D vjk_xbrl_account | ✅ not_impacted（排除证据充分） |
| E 模板/taxonomy/呈现 | ✅ not_impacted |
| F 1702/1705 | ✅ unknown |
| G 期初边界 | ✅ unknown |

---

Evaluator 完成，停止。
