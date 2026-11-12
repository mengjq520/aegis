# v0.3 Direction Selection Decision Record

**Decision ID:** IP-V03-DIRECTION-SELECTION-DECISION-v1  
**Date:** 2026-09-21  
**Phase:** STEP 07-D  
**Status:** DIRECTION_SELECTED

---

## Selected Research Direction

### Primary

| Field | Value |
|-------|-------|
| Direction ID | **RD-V03-001** |
| Name | **Possibly Impacted Action Boundary Stabilization** |
| Source Gaps | GAP-V03-D01, GAP-V03-D02 (G05 Unknown Boundary) |
| Research Question | RQ-V03-001 |
| Selection Score | **97 / 100** |

**Problem Statement（非 Solution）：**  
复杂 inherit 变更场景下，possibly_impacted artifact 的 action 判定不稳定，表现为 modification suppression 与 excessive certainty 双极错误，导致漏改或错改。

---

### Secondary（最多 2 个）

| Direction ID | Name | Score | Source Gap |
|--------------|------|-------|------------|
| RD-V03-002 | Multi-Layer Dependency Propagation Stability | 84 | GAP-V03-D06 |
| RD-V03-003 | ADD Task Morphology Planning Generalization | 83 | GAP-V03-D04 |

---

## 为什么选择 RD-V03-001 作为 Primary

1. **Evidence 最强** — v0.2 treatment lift 核心 residual；3/3 stable-wrong + 2/3 excessive certainty；SBR 6.25% 新信号
2. **Business Value 最高** — 漏改直接导致下游编码遗漏；inherit 类真实任务（T202608312679-2）高频
3. **Capability 核心** — action boundary 判定是 Implementation Planning 核心能力，非基础设施或工具链
4. **Validation 可行** — CASE-XBRL-003 已有完整 treatment/regression 实验基础设施
5. **可推广** — TF-03 task family 模式可扩展至其他 possibly_impacted 场景；非单客户问题
6. **Aegis 战略对齐** — 团队能力复制、托管领域复用、AI 研发治理（可验证的能力提升）

---

## 为什么不选择其他方向作为 Primary

| Direction | 不选 Primary 原因 |
|-----------|-------------------|
| RD-V03-002 Dependency | 与 boundary 强耦合；boundary 改善是 dependency 传播前提；validation feasibility 略低 |
| RD-V03-003 ADD Morphology | 正交 task family；适合 secondary 扩展泛化面，非 v0.2 最大 pain point |
| RD-V03-004 Decomposition | 部分由 boundary+dependency 改善间接解决；依赖 RD-V03-002 |
| RD-V03-005 Not-Impacted Gate | frequency LOW；v0.2 已 partial close |
| RD-V03-006 Validation Coverage | 治理/基础设施；非 planning capability 核心提升 |
| RD-V03-007 Metric Calibration | supporting 角色；G10 评估能力非 planning 逻辑 |

---

## 版本边界确认

| Version | Status |
|---------|--------|
| v0.2.0 | RELEASED — 未修改 |
| v0.3 | Research Direction Selected — **未进入 Implementation** |

| Integrity Check | Result |
|-----------------|--------|
| v0.2 Runtime Modified | false |
| v0.2 Skill Modified | false |
| v0.2 Contract Modified | false |
| Solution Designed | none |
| Rule/Prompt/Agent Created | none |

---

## NEXT

`SPEC_IMPLEMENTATION_PLANNING_INTERVENTION_V03`
