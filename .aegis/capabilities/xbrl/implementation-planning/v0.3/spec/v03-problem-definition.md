# v0.3 Problem Definition — Implementation Planning Intervention

**Document ID:** IP-V03-PROBLEM-DEFINITION-v1  
**Date:** 2026-09-21  
**Direction:** RD-V03-001 (Primary)

---

## 1. 当前 v0.2 能力是什么？

v0.2.0 是 **RELEASED** 的 Implementation Planning Capability，通过 RULE 机制将冻结的上游四件套（Requirement / Diff / Mapping / Impact）转化为结构化 `implementation-plan.yaml`。

**已验证能力：**
- 四件套上游 → change_units 分解与溯源
- Action taxonomy：MODIFY / ADD / UNKNOWN / VERIFY_ONLY / NO_CHANGE
- IP-R03 Mapper companion sweep、IP-R04 验证分解、IP-R05 not_impacted 门控
- TF-01 bounded bug-fix 稳定（CASE-009 cold 99；CASE-001 regression 99）

---

## 2. 当前限制是什么？

**Primary 限制（G05 Unknown Boundary）：**

在 **possibly_impacted** 场景下，v0.2 action 判定出现 **双极不稳定**：

| 模式 | 表现 | Evidence |
|------|------|----------|
| Modification Suppression | 3/3 Run 稳定 UNKNOWN，应 MODIFY | GAP-V03-D01; SBR 6.25% |
| Excessive Certainty | 2/3 Run 错误 MODIFY，应 UNKNOWN | GAP-V03-D02; P12 |

**Secondary 限制（不在 v0.3 Primary scope 内完整解决）：**
- G02：跨层 dependency 传播不稳定（RD-V03-002）
- G03：ADD 型 task morphology SCR 66.7%（RD-V03-003）

---

## 3. 为什么这个限制影响业务？

- **漏改（suppression）** → 下游编码遗漏 impacted artifact → inherit 类需求（T202608312679-2）交付缺陷
- **错改（excessive certainty）** → 不必要编码与验证成本 → 错误实施优先级
- **Stable-wrong** 比 stochastic drift 更危险 — 错误稳定重复，难以通过 rerun 发现
- v0.2 LIFT_PARTIAL 未达 LIFT_ACCEPTED 主因即此 residual

---

## 4. 为什么需要 v0.3？

| 维度 | 说明 |
|------|------|
| v0.2 已 RELEASED | 禁止 in-place 修改；需 NEW VERSION |
| Evidence 充分 | GAP-D01/D02 VALIDATED；H-V03-PRIMARY-01 可验证 |
| 核心 Capability 提升 | action boundary 是 planning 核心判定，非 peripheral fix |
| 业务驱动 | inherit task family 为真实高频需求形态 |
| Secondary 扩展 | v0.3 spec 预留 RD-V03-002/003 边界，Primary 先行 |

---

## 5. 为什么不是 v0.2 Bug Fix？

| 排除理由 | 说明 |
|----------|------|
| Release 政策 | v0.2.0 immutable；`capability-version-policy.yaml` 禁止 in-place edit |
| 非单点 Rule 错误 | 双极失败模式表明 v0.2 action boundary **设计不足**，非 IP-R01/R02 笔误 |
| 需 Contract 增强 | v0.3 需扩展 possibly_impacted 判定约束与 self_check，属 minor capability enhancement |
| 需新实验链 | treatment + regression + generalization + cold；非 hotfix 可覆盖 |
| 版本时间线 | v0.1 preserved → v0.2 released → v0.3 research-backed enhancement |
