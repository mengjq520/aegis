# Capability Card — xbrl-implementation-planning v0.2.0

## Capability Name

**xbrl-implementation-planning** — Implementation Planning Intervention v0.2.0

## Purpose

将 XBRL 报告工程上游产物（需求理解、Diff、字段映射、影响分析）转化为结构化、可执行的 **Implementation Plan**，供后续编码与验证阶段使用。v0.2 通过 RULE 机制强化变更单元溯源、未知项显式标记与自检约束。

## Input Contract

| Input | Required | Description |
|-------|----------|-------------|
| Requirement | Yes | 冻结的需求理解 YAML |
| Diff | Yes | 代码变更范围 / diff 产物 |
| Mapping | Yes | 需求到代码的字段映射 |
| Impact | Yes | 影响分析与风险标注 |

## Output Contract

- **Artifact:** `implementation-plan.yaml`
- **Schema:** `implementation-plan.schema.yaml` v1.0
- **Structure:** `change_units[]` with action, origin, ordering, verification, rollback, risk; plus `summary` and `self_check`

## Applicable Scenario

- XBRL 报告工程流水线中，上游四阶段（Requirement / Diff / Mapping / Impact）已完成且已冻结
- 需要将变更拆分为有序、可验证的 change units
- 需要显式 UNKNOWN / VERIFY_ONLY / NO_CHANGE 标记以降低过度推断风险

## Non Applicable Scenario

- 上游产物缺失或未冻结（缺 Requirement / Diff / Mapping / Impact 任一）
- 需要直接生成代码 patch 或具体行级实现细节
- 非 XBRL 报告工程域的通用项目规划

## Version

**0.2.0** — validated release (2026-09-21)

| Version | Status |
|---------|--------|
| 0.1.0 | development (preserved) |
| 0.2.0 | validated release |

## Validation Evidence

- **Independent Cold Validation:** PASS — CASE-XBRL-009 (3 runs, score 99)
- **Regression:** PASS — CASE-XBRL-001 (v0.1 → v0.2, score delta 0)
- **Treatment Lift:** ACCEPTED (LIFT_PARTIAL) — CASE-XBRL-003 (+6.17 avg score, 3/5 gaps closed)
- **Evidence:** `.aegis/evals/report-engineering/xbrl/implementation-planning-v02/cold-validation/final-evaluation/implementation-planning-v02-release-evidence.yaml`

## Known Limitations

- RULE 机制，无独立 Skill 资产；依赖 `.claude/rules/xbrl-implementation-planning-v02.md`
- Treatment Lift 为 LIFT_PARTIAL：2 项目标 gap 仅部分关闭，1 项新回归 gap 待 v0.3 研究
- 不输出具体 patch 内容或行号；仅规划层 change units
- Cold validation 基于单一 cold case（CASE-XBRL-009）；泛化性需后续版本扩展验证
