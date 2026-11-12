# CASE-XBRL-001 质量评估

> 评估时间：2026-09-18（严格对齐计划结构后）

## 评分

| 维度 | 分数 |
|------|------|
| A. Source Completeness | 82 |
| B. Baseline Reliability | 95 |
| C. Golden Reliability | 85 |
| D. Repeatability | 88 |
| E. Representativeness | 92 |
| **总分** | **88 / 100 — USABLE** |

## Definition of Done

- [x] 使用真实历史 XBRL 需求
- [x] 原始需求存在（requirement.md）
- [x] 输入材料存在（input/）
- [x] baseline 可确定（baseline.yaml + git commit）
- [x] 最终人工实现可确定（expected/code-diff/）
- [x] 核心字段 Mapping 可确定（expected/mapping/）
- [ ] 最终报表/XML/XBRL 结果 — **MISSING**（占位文件已建）
- [x] assertions 已建立（9 条，权重 100）
- [x] input 与 expected 物理隔离
- [x] Golden Leakage Review PASS
- [x] Case Quality >= 80
- [x] 未修改生产业务代码 / Skill / Workflow
- [x] 未 Commit / Push
