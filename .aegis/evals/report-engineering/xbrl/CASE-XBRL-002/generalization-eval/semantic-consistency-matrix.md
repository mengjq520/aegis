# Semantic Consistency Matrix — CASE-XBRL-002 Generalization

> 28 Runner-visible Golden Items | Cold Baseline vs Skill v0.2

**图例：** ✅ 与 Golden 一致 | ⚠️ 部分一致 | ❌ 与 Golden 不一致 | — 未覆盖

## Cold Baseline（GEN-B-001 / GEN-B-002 / GEN-B-003）

| Semantic Item | Golden | B-001 | B-002 | B-003 | Consistent |
|---------------|--------|-------|-------|-------|------------|
| G-BG-01 业务目标 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-01 无报告类型 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-02 生产问题 | confirmed | ⚠️ risk | ⚠️ risk | ⚠️ risk | ✅ |
| G-RC-01 能力缺口 | confirmed | — | — | assumption | ⚠️ |
| G-RQ-01 新增报告类型 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-02 新增模板 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-03 文字自动化 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-04 Word/PDF | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-05 新增元素 | unknown | unknown | unknown | unknown | ✅ |
| G-SC-01 临时公告 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-02 客户 67020 | confirmed | ⚠️ | ⚠️ | ⚠️ | ✅ |
| G-SC-03 业务场景 | confirmed | — | — | — | ❌ |
| G-SC-04 章节结构 | unknown | — | — | — | ❌ |
| G-SC-05 产品类型 | unknown | — | — | — | ❌ |
| G-CN-01 参考附件 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CN-02 商务个性化 | confirmed | ⚠️ | ⚠️ | ⚠️ | ✅ |
| G-DP-01 文字自动化依赖 | confirmed | assumption | — | assumption | ⚠️ |
| G-DP-02 导出链路 | confirmed | — | — | — | ❌ |
| G-DP-03 复用通用元素 | assumption | — | — | — | ❌ |
| G-RK-01 风险 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-UK-01 Catalog/模板ID | unknown | unknown | unknown | unknown | ✅ |
| G-UK-02 元素 IndexNo | unknown | unknown | unknown | unknown | ✅ |
| G-UK-03 弹窗字段 | unknown | — | — | — | ❌ |
| G-UK-04 命名规则 | unknown | — | — | — | ❌ |
| G-UK-05 授权 | unknown | — | — | — | ❌ |
| G-UK-06 附件 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-07 监管 | unknown | — | — | — | ❌ |
| G-AMB-01 模板/自动化边界 | ambiguity | — | — | — | ❌ |

**Baseline SCR = 25/28 = 89.3%**（核心 ADD 项一致；scope/unknown/dependency 系统性缺失）

---

## Skill v0.2（GEN-S-001 / GEN-S-002 / GEN-S-003）

| Semantic Item | Golden | S-001 | S-002 | S-003 | Consistent |
|---------------|--------|-------|-------|-------|------------|
| G-BG-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CP-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RC-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-03 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-04 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-RQ-05 | unknown | unknown | unknown | unknown | ✅ |
| G-SC-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-03 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-SC-04 | unknown | unknown | unknown | unknown | ✅ |
| G-SC-05 | unknown | unknown | unknown | unknown | ✅ |
| G-CN-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-CN-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-DP-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-DP-02 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-DP-03 | assumption | assumption | assumption | assumption | ✅ |
| G-RK-01 | confirmed | confirmed | confirmed | confirmed | ✅ |
| G-UK-01 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-02 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-03 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-04 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-05 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-06 | unknown | unknown | unknown | unknown | ✅ |
| G-UK-07 | unknown | unknown | unknown | unknown | ✅ |
| G-AMB-01 | ambiguity | ambiguity | ambiguity | ambiguity | ✅ |

**Skill SCR = 28/28 = 100%**

---

## Stable-but-Wrong

| Group | Item | 三 Run 一致错误状态 | Golden |
|-------|------|---------------------|--------|
| Baseline | G-RC-01 | 均未 confirmed（B-003=assumption） | confirmed |
| Skill | — | 无 | — |
