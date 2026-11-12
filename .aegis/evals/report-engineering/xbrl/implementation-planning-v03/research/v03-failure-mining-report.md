# v0.3 Failure Mining Report — Implementation Planning

**Report ID:** IP-V03-FAILURE-MINING-v1  
**Date:** 2026-09-21  
**Source:** v0.2 Evaluation Chain (no v0.2 asset modification)

---

## 1. Evaluation Corpus

| Case | Role | Version | Decision | Avg Score |
|------|------|---------|----------|-----------|
| CASE-XBRL-001 | Baseline / Regression | v0.1→v0.2 | REGRESSION_PASS | 99.0 |
| CASE-XBRL-002 | Generalization | v0.1 | GENERALIZATION_PARTIAL | 95.0 |
| CASE-XBRL-003 | Development / Treatment | v0.1→v0.2 | LIFT_PARTIAL | 83.33→89.50 |
| CASE-XBRL-009 | Independent Cold | v0.2 | COLD_VALIDATED_PASS | 99.0 |

---

## 2. Success Cases

### 2.1 CASE-XBRL-001 — Regression Anchor (v0.2)

- 三 Run score 99，v0.2 未破坏已验证 baseline 行为
- Guardrail 全 PASS：无 impact→MODIFY 越界、无 verification_only 误改、无 forced unknown
- **Success pattern:** 输入完整、impact 明确、变更范围有限（汇丰晋信科目方案修复 T202607131539 类）

### 2.2 CASE-XBRL-009 — Independent Cold (v0.2)

- 三 Run 完美一致，P01-P18 全部为 0
- ReplaceUtil 修复（T202607210624）：MODIFY + unit test ADD + VERIFY_ONLY 组合正确
- **Success pattern:** 单模块 bug fix、上游四件套冻结、change scope 局部、无多 artifact 竞争

### 2.3 v0.2 Closed Gaps (CASE-XBRL-003 Treatment)

| Gap | v0.1 Failure | v0.2 Outcome |
|-----|--------------|--------------|
| GAP-V2-01 Mapper sweep | 3/3 MISS VERIFY_ONLY | CLOSED |
| GAP-V2-02 Grade pairing | 3/3 MISS validation CU | CLOSED |
| GAP-V2-05 Instancebase table | UNKNOWN vs VERIFY | CLOSED |

---

## 3. Failure Cases

### 3.1 Systematic Failures (v0.1 Cold — CASE-XBRL-003)

| ID | Taxonomy | Description | v0.2 Status |
|----|----------|-------------|-------------|
| SF-01 | P01 | Mapper/Criteria VERIFY_ONLY 遗漏 | CLOSED by IP-R03 |
| SF-02 | P01 | RQ-04 配对验证未独立 CU | CLOSED by IP-R04 |

### 3.2 Residual / New Failures (v0.2 Treatment — CASE-XBRL-003)

| Signal | Taxonomy | Runs | Description |
|--------|----------|------|-------------|
| Modification Suppression | P04/SBR | 3/3 | InstancebaseDto stable UNKNOWN vs golden MODIFY |
| Excessive Certainty | P12 | 2/3 | DirectoryDto MODIFY vs golden UNKNOWN |
| Verify Inflation | P03 | 1/3 | OTHER-INHERIT VERIFY vs NO_CHANGE |

### 3.3 Generalization Failures (CASE-XBRL-002)

- SCR 66.7% — possibly_impacted 服务层 MODIFY/VERIFY 跨 Run 不稳定
- AUTO-CONFIG unknown upstream 不得强行 VERIFY（IP-G-003）
- ADD 型任务（份额净值精度）与 MODIFY/inherit 型行为模式不同

---

## 4. Boundary Cases

### 4.1 Evaluator Granularity Mismatch (CASE-XBRL-001)

Run 产出 IMP-ATOM-LAYER、IMP-MAPPER-XML-MYSQL、IMP-VALIDATE-MODULE 额外 CU — 忠实 IA，Golden 合并。非 Failure 但暴露 **G01/G04** 边界。

### 4.2 Stable-But-Wrong (CASE-XBRL-003 v0.2)

InstancebaseDto 三 Run 一致 UNKNOWN — SCR 提升但语义错误稳定化，比 stochastic 更危险。

### 4.3 Metric Gate Tension

| Metric | CASE-003 v0.2 | Gate | Note |
|--------|---------------|------|------|
| SCR | 81.25% | 90% | Lift 显著但未达 gate |
| UCR | 79.17% | — | 因 InstancebaseDto suppression 下降 7.5pp |
| SBR | 6.25% | — | 新 over-correction 信号 |

---

## 5. Success Boundary

v0.2 在以下条件下有效：

1. **输入完整** — Requirement / Diff / Mapping / Impact 四件套冻结且一致
2. **影响明确** — impact 项 action 建议清晰（impacted / possibly_impacted / not_impacted / verification_only）
3. **Change Scope 有限** — 单模块或少量 artifact（如 ReplaceUtil 修复）
4. **任务形态匹配** — MODIFY/bug-fix 型优于大型 inherit/ADD 多模块型
5. **无 upstream 粒度分裂** — IA 项数与规划目标粒度一致

---

## 6. Failure Boundary

v0.2 在以下条件下失效或部分失效：

1. **possibly_impacted 边界模糊** — DTO/table 层 upstream unknown 与 impacted 信号冲突
2. **跨系统 / 多模块** — inherit 工作流 Interface+DTO+Directory+Workflow 同时变更
3. **多阶段发布** — 未在 eval corpus 验证；推断为 large decomposition 风险
4. **复杂依赖链** — data_dependency 跨 Service→Mapper→Table→DTO 多层
5. **ADD/CONFIGURE 型任务** — CASE-002 SCR 不足，与 CASE-009 cold 形态不同
6. **Over-correction 回摆** — v0.2 修复 sweep/decomposition 后引入 modification suppression 或 excessive certainty

---

## 7. Research Implications

- v0.2 Release 有效但 **LIFT_PARTIAL + single cold case** 限制泛化声明
- 最高优先级研究区：**G05 Unknown Boundary**（stable-wrong 与 excessive certainty 成对出现）
- 次优先级：**G03 Generalization**（ADD 型 + 多 cold case 策略）
- 禁止方向：直接 patch v0.2 Rule 修 CASE-003 residual — 须 v0.3 新版本
