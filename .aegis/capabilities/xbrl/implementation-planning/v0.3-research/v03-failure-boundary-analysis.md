# v0.3 Failure Boundary Analysis

**Document ID:** IP-V03-FAILURE-BOUNDARY-v1  
**Date:** 2026-09-21

---

## Question

什么情况下 v0.2 能力不足？

---

## Failure Conditions

### 1. 跨层依赖复杂

- Service → Mapper → Table → DTO → Workflow 多层 data_dependency 同时存在
- v0.2 IP-R03 仅覆盖 Mapper sweep 单点，无系统性传播
- **Evidence:** GAP-V03-D06; TF-03 CASE-XBRL-003
- **Gap:** G02

### 2. possibly_impacted 边界模糊

- upstream field/mapping ambiguity 与 impact impacted 信号冲突
- 表现为 suppression（稳定 UNKNOWN）或 excessive certainty（稳定 MODIFY）
- **Evidence:** GAP-V03-D01, D02; SBR 6.25%, UCR -7.5pp
- **Gap:** G05

### 3. 大型多 artifact 变更

- 5+ change units 跨 Interface/DTO/Directory/Workflow/Mapper
- action 与 ordering 跨 Run 漂移
- **Evidence:** CI-01/02/03; SCR 81.25%
- **Gap:** G07

### 4. ADD/CONFIGURE 型任务

- 新报告类型 + 模板 + 元素 + config-before-code 流程
- 与 MODIFY/inherit 决策树不匹配
- **Evidence:** TF-02 SCR 66.7%; possibly_impacted 服务层不稳定
- **Gap:** G03

### 5. 验证覆盖不足（结构性）

- Release 仅 1 cold case（bug-fix 形态）
- inherit/ADD 形态无 independent cold pass
- **Evidence:** capability-card Known Limitations
- **Gap:** G03 (D05)

### 6. 上游粒度分裂

- IA 输出粒度与 planning 目标不一致
- Planning 无法协商或归一化
- **Evidence:** CASE-001 informational; pipeline 架构
- **Gap:** G08 (D10)

### 7. 长期演进 / 多版本并行（推断，未直接 eval）

- eval corpus 未覆盖 multi-phase release
- 基于 TF-03 decomposition 不稳定推断风险
- **Confidence:** low — flagged for 07-C validation

---

## Failure Boundary Statement

> v0.2 在 **多层依赖 + ambiguous possibly_impacted + 大型 decomposition + ADD 型任务 + 单一 cold 覆盖** 条件下能力不足或仅 partial 支持。  
> 核心 failure zone: **TF-03 inherit workflow**。

---

## v0.2 Isolation

| Asset | Modified |
|-------|----------|
| Runtime | false |
| Skill | false |
| Contract | false |
