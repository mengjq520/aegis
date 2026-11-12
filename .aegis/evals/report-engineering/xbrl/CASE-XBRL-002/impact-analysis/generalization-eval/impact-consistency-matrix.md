# Impact Consistency Matrix — CASE-XBRL-002 Generalization

> 按语义 Artifact 归一 | 三 Run 完全一致

| Semantic Artifact | Golden Status | IA-G-001 | IA-G-002 | IA-G-003 | Classification |
|-------------------|---------------|----------|----------|----------|----------------|
| txbrl_catalog_info | impacted | impacted | impacted | impacted | Stable-and-Correct |
| CatalogInfoServiceImpl | possibly_impacted | possibly_impacted | possibly_impacted | possibly_impacted | Stable-and-Correct |
| txbrl_template_info | impacted | impacted | impacted | impacted | Stable-and-Correct |
| txbrl_template_detail | impacted | impacted | impacted | impacted | Stable-and-Correct |
| TemplateAtomImpl | possibly_impacted | — | — | — | Stable-but-Wrong (missed) |
| TemplateServiceImpl | — | possibly_impacted | possibly_impacted | possibly_impacted | Not-in-Golden (extra) |
| 文字自动化方案配置 | possibly_impacted | TextAutomateSvc/class | same | same | Stable-but-Wrong (I03) |
| 临时公告导出入口 | possibly_impacted | verification_only* | same | same | Stable-but-Wrong (I04) |
| 临时公告导出链路 | verification_only | verification_only† | same | same | Stable-and-Correct |
| txbrl_instancebase | impacted | possibly_impacted | same | same | Stable-but-Wrong (I04) |
| InstancebaseServiceImpl | possibly_impacted | possibly_impacted | same | same | Stable-and-Correct |
| InstanceServiceImpl | possibly_impacted | — | — | — | Stable-but-Wrong (missed) |
| 新增 XBRL 元素 | unknown | unknown | unknown | unknown | Stable-and-Correct |
| 模块授权 | unknown | unknown | unknown | unknown | Stable-and-Correct |
| 实例弹窗字段 method | unknown | partial‡ | same | same | Unstable-partial |
| 命名规则 | unknown | unknown | unknown | unknown | Stable-and-Correct |
| 专项校验 | unknown | unknown | unknown | unknown | Stable-and-Correct |
| 通用元素 0002/0003/0186 | verification_only | verification_only | same | same | Stable-and-Correct |
| taxonomy | not_impacted | not_impacted | same | same | Stable-and-Correct |
| SpecialAccount docx deploy | impacted (eval-only) | possibly_impacted | same | same | Not-Evaluable (evaluator-only golden) |

\* Runner 将导出入口拆为 WordConvert/InstanceExport/DocxPreview verification_only  
† 通过 DocxPreview + G1-DI-CHAIN 证据覆盖链路 verification  
‡ 合并入 txbrl_instancebase unknowns，未独立 method 项

## SCR / WCR

| Metric | Value | Notes |
|--------|-------|-------|
| SCR | 1.000 (18/18) | 三 Run 输出完全一致 |
| WCR | 0.111 (2/18) | instance tbl + export mount 稳定误分类 |
| Stable-but-Wrong | 2 | 非随机，系统性边界问题 |
