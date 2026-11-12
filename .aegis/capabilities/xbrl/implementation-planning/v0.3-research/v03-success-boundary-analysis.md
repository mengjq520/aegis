# v0.3 Success Boundary Analysis

**Document ID:** IP-V03-SUCCESS-BOUNDARY-v1  
**Date:** 2026-09-21

---

## Question

v0.2 在哪些情况下表现稳定？

---

## Stable Conditions

### 1. 输入完整

- Requirement / Diff / Mapping / Impact 四件套冻结且互相引用一致
- **Evidence:** CASE-001 regression 99；CASE-009 cold 99

### 2. 范围明确

- Change scope 限于少量 artifact（1–3 个 change units 主导）
- Impact 项 action 建议清晰（impacted / not_impacted / verification_only 无歧义）
- **Evidence:** CASE-009 ReplaceUtil MODIFY + test ADD + VERIFY_ONLY 三 Run 一致

### 3. 影响链清晰

- 无 competing possibly_impacted 信号
- data_dependency 链短（≤2 层）或已被 v0.2 Rule 显式覆盖（Mapper sweep）
- **Evidence:** GAP-V2-01/02 CLOSED；CASE-001 guardrail 全 PASS

### 4. 依赖简单

- 单模块 bug fix 或 logic fix
- 不涉及 Interface + DTO + Workflow 同时变更
- **Evidence:** TF-01 task family（T202608240450, T202607210624）

### 5. Task Family 匹配

| Task Family | v0.2 Stability | Avg Score |
|-------------|----------------|-----------|
| TF-01 Element Logic Fix | **Stable** | 99.0 |
| TF-02 Report/Template ADD | Partial | 95.0 (SCR 66.7%) |
| TF-03 Multi-layer Inherit | Partial | 89.5 post-lift |

---

## Stability Indicators (Metrics)

When stable, v0.2 consistently achieves:

- IPAR/IPCR ≥ 0.95
- FAR = 0
- SCR = 1.0
- WCR/HCR/SBR = 0

---

## Success Boundary Statement

> v0.2 在 **完整上游 + 有限范围 + 清晰 impact + 简单依赖 + TF-01 类任务** 下表现稳定且可重复。  
> 超出此边界进入 partial 或 failure 区域。
