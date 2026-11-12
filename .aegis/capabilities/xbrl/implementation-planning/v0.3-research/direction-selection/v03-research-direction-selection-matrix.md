# v0.3 Research Direction Selection Matrix

**Matrix ID:** IP-V03-DIRECTION-SELECTION-MATRIX-v1  
**Date:** 2026-09-21

---

| Direction | Problem | Evidence | Value | Risk | Validation | Score | Decision |
|-----------|---------|----------|-------|------|------------|-------|----------|
| **RD-V03-001** | possibly_impacted 双极 action 错误（suppression + certainty） | D01 3/3 stable-wrong; D02 2/3 P12; SBR 6.25% | HIGH | LOW | CASE-003 P04/SBR/UCR | **97** | **PRIMARY** |
| RD-V03-002 | 跨层 dependency 传播不稳定 | GC-CV-01; GAP-V2-03 partial | HIGH | MED | TF-03 dependency trace + SCR | 84 | SECONDARY |
| RD-V03-003 | ADD 型任务 SCR 66.7% | CASE-002 generalization 3/3 | HIGH | LOW | CASE-002 SCR≥90% | 83 | SECONDARY |
| RD-V03-004 | 大型 decomposition 漂移 | CI-01/02/03; SCR 81.25% | MED | MED | CASE-003 consistency | 75 | DEFERRED |
| RD-V03-005 | not_impacted VERIFY inflation | 1/3 run residual | MED | LOW | not_impacted matrix | 67 | DEFERRED |
| RD-V03-006 | 单一 cold case 覆盖 | capability-card limitation | MED | LOW | cold selection round 3 | 69 | DEFERRED |
| RD-V03-007 | metric masking stable-wrong | SCR↑ UCR↓ SBR↑ | MED | LOW | metric replay | 68 | DEFERRED |

---

## Selected Configuration

| Role | Direction ID | Name |
|------|--------------|------|
| **Primary** | RD-V03-001 | Possibly Impacted Action Boundary Stabilization |
| Secondary 1 | RD-V03-002 | Multi-Layer Dependency Propagation Stability |
| Secondary 2 | RD-V03-003 | ADD Task Morphology Planning Generalization |

---

## Why PRIMARY = RD-V03-001

1. **Evidence Strongest** — stable-wrong on 3/3 runs; paired dual failure mode
2. **Business Value Highest** — 漏改/错改直接关联 inherit 类真实交付（T202608312679-2）
3. **Core Capability** — action boundary 是 Implementation Planning 核心判定，非基础设施
4. **Validation Clear** — existing CASE-003 treatment metrics as gate
5. **Aegis Strategic** — 团队能力复制 + 托管领域复用 + AI 研发治理

## Why NOT Others as Primary

| Direction | Reason |
|-----------|--------|
| RD-V03-002 | 依赖 boundary 判定先行；validation feasibility 略低 |
| RD-V03-003 | 正交 task family；适合 secondary 扩展泛化 |
| RD-V03-004 | 部分由 D01/D02/D06 改善间接解决 |
| RD-V03-005/006/007 | 非核心 planning 能力提升或 supporting 角色 |
