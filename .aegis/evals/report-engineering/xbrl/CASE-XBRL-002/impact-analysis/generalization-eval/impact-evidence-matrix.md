# Impact Evidence Matrix — CASE-XBRL-002 Generalization

| Artifact | Exists | Runner Visible | Upstream Trace | Dep Path | Golden Status | G-001 | G-002 | G-003 | Evaluation |
|----------|--------|----------------|----------------|----------|---------------|-------|-------|-------|------------|
| txbrl_catalog_info | ✅ | ✅ | ✅ | ✅ | impacted | impacted | impacted | impacted | ✅ Correct |
| CatalogInfoServiceImpl | ✅ | ✅ | ✅ | ✅ | possibly | possibly | possibly | possibly | ✅ Correct |
| txbrl_template_info | ✅ | ✅ | ✅ | ✅ | impacted | impacted | impacted | impacted | ✅ Correct |
| txbrl_template_detail | ✅ | ✅ | ✅ | ✅ | impacted | impacted | impacted | impacted | ✅ Correct |
| TemplateAtomImpl | ✅ patch | ✅ | — | — | possibly | — | — | — | ❌ I01 Missed |
| 文字自动化 config | ⚠️表未知 | ✅ | ✅ | ✅ | possibly | class | class | class | ⚠️ I03 |
| 导出入口 interface | ✅ | ✅ | ✅ | partial | possibly | verif | verif | verif | ❌ I04 |
| 导出链路 workflow | ✅ | ✅ | ✅ | ✅ | verification | verif | verif | verif | ✅ Correct |
| txbrl_instancebase | ✅ | ✅ | ✅ | ✅ | impacted | possibly | possibly | possibly | ❌ I04 |
| InstancebaseServiceImpl | ✅ | ✅ | ✅ | ✅ | possibly | possibly | possibly | possibly | ✅ Correct |
| InstanceServiceImpl | ✅ patch | ✅ | — | — | possibly | — | — | — | ❌ I01 Missed |
| 新增元素 | unknown | ✅ | ✅ | incomplete | unknown | unknown | unknown | unknown | ✅ Correct |
| 授权 config | unknown | ✅ | ✅ | incomplete | unknown | unknown | unknown | unknown | ✅ Correct |
| 弹窗字段 method | unknown | ✅ | partial | incomplete | unknown | partial | partial | partial | ⚠️ partial |
| 命名规则 | unknown | ✅ | ✅ | incomplete | unknown | unknown | unknown | unknown | ✅ Correct |
| 校验 rule | unknown | ✅ | ✅ | incomplete | unknown | unknown | unknown | unknown | ✅ Correct |
| 通用元素 | ✅ | ✅ | ✅ | ✅ | verification | verif | verif | verif | ✅ Correct |
| taxonomy | N/A change | ✅ | ✅ | ✅ | not_impacted | not | not | not | ✅ Correct |

## Evidence Strength Legend

- **Strong**: Requirement→Diff→Mapping→Code 完整链
- **Partial**: 缺 method/字段名但 upstream 对齐
- **Weak**: 仅概念层推断

## Patch 辅助（Evaluator-only，Runner 未读）

- `TemplateAtomImpl.java` — 模板筛选扩展
- `InstanceServiceImpl.java` — 模板选择逻辑
- `TxbrlInstancebaseMapper.xml` — precision_adj_date/share 字段
- `130241.docx` — Word 模板 deployment
